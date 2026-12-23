#include "CurseOfAlduin.h"

// (Dec 23, two crashes in the stress test) Precision settles a blow a frame after the blade touched: by then the one who swung may have
// been put away - dawn, your fall, a summon's time up - and Skyrim works out the damage of someone with no body left (a null read in
// its damage function). Precision asks its listeners before each blow is settled: one from or on somebody put away is called off.
// The interface below is the part we use of Precision's own for other mods (PrecisionAPI.h, ersh1/Precision: "copy this file into your
// own project if you wish to use this API"), its first call only - the order of its table is what matters.
namespace PRECISION_API
{
	enum class APIResult : std::uint8_t { OK, AlreadyRegistered, NotRegistered };
	struct PreHitModifier
	{
		std::uint8_t modifierType;
		std::uint8_t modifierOperation;
		float        modifierValue;
	};
	struct PreHitCallbackReturn
	{
		bool                        bIgnoreHit = false;
		std::vector<PreHitModifier> modifiers;
	};
	struct PrecisionHitData
	{
		RE::Actor*          attacker;
		RE::TESObjectREFR*  target;
		void*               hitRigidBody;
		void*               hittingRigidBody;
		RE::NiPoint3        hitPos;
		RE::NiPoint3        separatingNormal;
		RE::NiPoint3        hitPointVelocity;
		std::uint32_t       hitBodyShapeKey;
		std::uint32_t       hittingBodyShapeKey;
	};
	using PreHitCallback = std::function<PreHitCallbackReturn(const PrecisionHitData&)>;
	class IVPrecision1
	{
	public:
		virtual APIResult AddPreHitCallback(SKSE::PluginHandle a_myPluginHandle, PreHitCallback&& a_preHitCallback) noexcept = 0;
	};
}

namespace coa::PrecisionHits
{
	namespace
	{
		std::atomic<int> g_off{ 0 };
		bool Gone(const RE::Actor* a_a)
		{
			return !a_a || a_a->IsDeleted() || a_a->IsDisabled() || !const_cast<RE::Actor*>(a_a)->GetActorRuntimeData().currentProcess;
		}
	}
	void Install()
	{
		static bool done = false;
		if (std::exchange(done, true)) return;
		const auto mod = ::GetModuleHandleW(L"Precision.dll");
		if (!mod) return;
		using Ask = void* (*)(std::uint8_t);
		auto* ask = reinterpret_cast<Ask>(::GetProcAddress(mod, "RequestPluginAPI"));
		auto* api = ask ? static_cast<PRECISION_API::IVPrecision1*>(ask(0)) : nullptr;
		if (!api) { logger::warn("precision: its interface not given - blows by those put away not called off"); return; }
		const auto r = api->AddPreHitCallback(SKSE::GetPluginHandle(), [](const PRECISION_API::PrecisionHitData& a_hit) {
			PRECISION_API::PreHitCallbackReturn out;
			auto* on = a_hit.target ? a_hit.target->As<RE::Actor>() : nullptr;
			out.bIgnoreHit = Gone(a_hit.attacker) || !a_hit.target || a_hit.target->IsDeleted() || a_hit.target->IsDisabled() || (on && Gone(on));
			if (out.bIgnoreHit && ++g_off <= 10) logger::info("precision: a blow by {} on {} called off - put away meanwhile", a_hit.attacker ? a_hit.attacker->GetName() : "nobody", a_hit.target ? a_hit.target->GetName() : "nothing");
			return out;
		});
		logger::info("precision: blows by those put away are called off ({})", r == PRECISION_API::APIResult::OK ? "on" : "not taken");
	}
}
