#include <algorithm>
#include <atomic>
#include <chrono>
#include <cstdint>
#include <mutex>
#include <sstream>
#include <string>
#include <thread>
#include <vector>

#define WIN32_LEAN_AND_MEAN
#define NOMINMAX
#define NOGDI
#include <Windows.h>

namespace
{
	constexpr wchar_t kPipeName[] = L"\\\\.\\pipe\\FO4KeybindStudio";
	constexpr auto kPollInterval = std::chrono::milliseconds(150);

	constexpr const char* kContextNames[] = {
		"MainGameplay",
		"BasicMenuNav",
		"ThumbNav",
		"VirtualController",
		"Cursor",
		"LThumbCursor",
		"Console",
		"DebugText",
		"Book",
		"DebugOverlay",
		"TFC",
		"DebugMap",
		"Lockpick",
		"VATS",
		"VATSPlayback",
		"MultiActivate",
		"Workshop",
		"Scope",
		"SitWait",
		"LooksMenu",
		"WorkshopAddendum",
		"PauseMenu",
		"LevelupMenu",
		"LevelupMenuPrevNext",
		"MainMenu",
		"QuickContainerMenu",
		"SpecialActivateRollover",
		"TwoButtonRollover",
		"QuickContainerMenuPerk",
		"VertiBird",
		"PlayBinkMenu",
		"RobotModAddendum",
		"CreationClub",
	};

	const char* ContextName(RE::UserEvents::INPUT_CONTEXT_ID a_id) noexcept
	{
		const auto idx = static_cast<std::size_t>(a_id);
		if (idx < std::size(kContextNames)) {
			return kContextNames[idx];
		}
		return "Unknown";
	}

	std::string EscapeJson(const std::string& a_in)
	{
		std::string out;
		out.reserve(a_in.size() + 8);
		for (char c : a_in) {
			switch (c) {
			case '\\':
				out += "\\\\";
				break;
			case '"':
				out += "\\\"";
				break;
			case '\n':
				out += "\\n";
				break;
			case '\r':
				out += "\\r";
				break;
			case '\t':
				out += "\\t";
				break;
			default:
				out.push_back(c);
				break;
			}
		}
		return out;
	}

	std::mutex g_menuMutex;
	std::vector<std::string> g_openMenus;
	std::atomic<bool> g_running{ false };
	std::thread g_pipeThread;

	class MenuWatcher final : public RE::BSTEventSink<RE::MenuOpenCloseEvent>
	{
	public:
		static MenuWatcher* GetSingleton()
		{
			static MenuWatcher instance;
			return &instance;
		}

		static void Install()
		{
			if (const auto ui = RE::UI::GetSingleton(); ui) {
				ui->RegisterSink(GetSingleton());
				REX::INFO("FO4KeybindStudioLive: registered MenuOpenCloseEvent sink"sv);
			}
		}

		RE::BSEventNotifyControl ProcessEvent(
			const RE::MenuOpenCloseEvent& a_event,
			RE::BSTEventSource<RE::MenuOpenCloseEvent>*) override
		{
			const std::string name{ a_event.menuName.c_str() };
			if (!name.empty()) {
				std::lock_guard lock(g_menuMutex);
				auto it = std::find(g_openMenus.begin(), g_openMenus.end(), name);
				if (a_event.opening) {
					if (it == g_openMenus.end()) {
						g_openMenus.push_back(name);
					}
				} else if (it != g_openMenus.end()) {
					g_openMenus.erase(it);
				}
			}
			return RE::BSEventNotifyControl::kContinue;
		}
	};

	std::string BuildSnapshotJson()
	{
		RE::UserEvents::INPUT_CONTEXT_ID topCtx = RE::UserEvents::INPUT_CONTEXT_ID::kMainGameplay;
		std::vector<std::string> stackNames;

		if (const auto cm = RE::ControlMap::GetSingleton(); cm) {
			if (!cm->contextPriorityStack.empty()) {
				topCtx = cm->contextPriorityStack.back().get();
				stackNames.reserve(cm->contextPriorityStack.size());
				for (const auto ctx : cm->contextPriorityStack) {
					stackNames.emplace_back(ContextName(ctx.get()));
				}
			}
		}

		std::vector<std::string> menusCopy;
		{
			std::lock_guard lock(g_menuMutex);
			menusCopy = g_openMenus;
		}

		bool inCombat = false;
		bool inPowerArmor = RE::PowerArmor::PlayerInPowerArmor();
		bool sneaking = false;
		bool weaponDrawn = false;

		if (const auto player = RE::PlayerCharacter::GetSingleton(); player) {
			inCombat = player->IsInCombat();
			sneaking = player->IsSneaking();
			weaponDrawn = player->GetWeaponMagicDrawn();
		}

		std::ostringstream oss;
		oss << "{\"version\":1"
			<< ",\"topContext\":\"" << ContextName(topCtx) << "\""
			<< ",\"contextId\":" << static_cast<int>(topCtx)
			<< ",\"contextStack\":[";
		for (std::size_t i = 0; i < stackNames.size(); ++i) {
			if (i > 0) {
				oss << ',';
			}
			oss << '"' << stackNames[i] << '"';
		}
		oss << "],\"openMenus\":[";
		for (std::size_t i = 0; i < menusCopy.size(); ++i) {
			if (i > 0) {
				oss << ',';
			}
			oss << '"' << EscapeJson(menusCopy[i]) << '"';
		}
		oss << "]"
			<< ",\"inCombat\":" << (inCombat ? "true" : "false")
			<< ",\"inPowerArmor\":" << (inPowerArmor ? "true" : "false")
			<< ",\"sneaking\":" << (sneaking ? "true" : "false")
			<< ",\"weaponDrawn\":" << (weaponDrawn ? "true" : "false")
			<< "}\n";
		return oss.str();
	}

	void PipeServerLoop()
	{
		while (g_running.load(std::memory_order_acquire)) {
			HANDLE pipe = CreateNamedPipeW(
				kPipeName,
				PIPE_ACCESS_OUTBOUND,
				PIPE_TYPE_BYTE | PIPE_WAIT,
				1,
				4096,
				0,
				0,
				nullptr);

			if (pipe == INVALID_HANDLE_VALUE) {
				std::this_thread::sleep_for(std::chrono::seconds(1));
				continue;
			}

			const BOOL connected = ConnectNamedPipe(pipe, nullptr) ? TRUE : (GetLastError() == ERROR_PIPE_CONNECTED);
			if (!connected) {
				CloseHandle(pipe);
				continue;
			}

			std::string lastSent;
			while (g_running.load(std::memory_order_acquire)) {
				const std::string payload = BuildSnapshotJson();
				if (payload != lastSent) {
					DWORD written = 0;
					const BOOL ok = WriteFile(
						pipe,
						payload.data(),
						static_cast<DWORD>(payload.size()),
						&written,
						nullptr);
					if (!ok || written != payload.size()) {
						break;
					}
					lastSent = payload;
				}
				std::this_thread::sleep_for(kPollInterval);
			}

			DisconnectNamedPipe(pipe);
			CloseHandle(pipe);
		}
	}

	void StartPipeServer()
	{
		if (g_running.exchange(true, std::memory_order_acq_rel)) {
			return;
		}
		g_pipeThread = std::thread(PipeServerLoop);
		g_pipeThread.detach();
	}

	void MessageHandler(F4SE::MessagingInterface::Message* a_msg)
	{
		if (a_msg->type == F4SE::MessagingInterface::kGameLoaded) {
			MenuWatcher::Install();
			StartPipeServer();
		}
	}
}

WIO_PLUGIN_VERSION("FO4KeybindStudioLive", "Allison Payne", 0, 1, 0);

F4SE_PLUGIN_LOAD(const F4SE::LoadInterface* a_f4se)
{
	if (!WIO::Init(a_f4se, "FO4KeybindStudioLive"sv)) {
		return false;
	}

	REX::INFO("FO4KeybindStudioLive loaded"sv);

	if (const auto messaging = F4SE::GetMessagingInterface(); messaging) {
		messaging->RegisterListener(MessageHandler);
	}

	return true;
}
