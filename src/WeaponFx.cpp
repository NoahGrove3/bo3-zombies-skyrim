#include "CurseOfAlduin.h"

#include <cctype>

// (Noah, 2026-11-24: "give me previews for all the weapon effects we make for my mod so we don't have to use that nexus mod" -
// the Curse Weapon Effects page, his pick of five looks for each weapon) each weapon of ours wears its own effect: an art model
// fitted to that weapon's model (tools/weaponfx.py - a living sheet along its real edges and a glow worked into its steel), hung
// on the weapon in the hand, in third person and in first, while it is drawn. Built in the weapon model's own space, it is hung
// under the weapon's own node (so the weapon's scale and turn carry it), or the hand's WEAPON node if that has none.
namespace coa::WeaponFx
{
	namespace
	{
		struct Hung
		{
			RE::NiPointer<RE::NiAVObject> obj;
			std::string                   path;
			float                         gain = -1.0f;   // (the tier strength applied to it)
			int                           shown = -9;     // (the tier whose parts are shown)
			float                         tipK = 1.0f;    // (the tip's swell, a cast's pulse)
			std::vector<std::pair<RE::BSEffectShaderMaterial*, RE::NiColorA>> base;   // (each effect shader's own colour, before the tier's strength)
			void Detach()
			{
				if (obj && obj->parent) obj->parent->DetachChild2(obj.get());
			}
		};
		Hung g_hung[2][2];   // [hand: 0 right, 1 left][0 third person, 1 first person]
		std::chrono::steady_clock::time_point g_pulseAt{};   // (the last cast: the wand's tip swells)

		// (Noah, Nov 29: "not as overwhelming and busy to look at but a larger difference between how base - tier 1 - tier 2 - tier 3 -
		// & Legendary animations look") each tier shows more of the look's own parts, by their names (tools/weaponfx.py: e<edge>_<strip>_
		// <out|cross|diagp|diagm> the sheets along the edges, shell / fill the skins over the faces, m<n> and aura_ the motes and glow, a
		// layered look's parts after l1_): I the faces' skin alone, II and one clean line along the edges, III the whole look, Legendary
		// the whole look and its second laid over it. The workshop's previews show the same parts (docs/workshop/v2 app.js TIER_PARTS).
		bool TierShows(std::string_view a_name, int a_tier)
		{
			std::string_view n = a_name;
			int layer = 0;
			for (bool again = true; again;) {   // (its part's prefix p0_, its layer's l1_)
				again = false;
				if (n.size() > 3 && (n[0] == 'p' || n[0] == 'l') && std::isdigit(static_cast<unsigned char>(n[1])) && n[2] == '_') {
					if (n[0] == 'l') layer = n[1] - '0';
					n.remove_prefix(3), again = true;
				}
			}
			if (a_tier >= 4) return true;
			if (layer > 0) return false;
			if (a_tier >= 3) return true;
			const bool face = n.starts_with("shell") || n.starts_with("fill");
			if (a_tier <= 1) return face;
			// Tier II: the faces and the first sheet's outward line
			if (face) return true;
			return n.size() > 2 && n[0] == 'e' && n.find("_0_out") != std::string_view::npos;
		}
		std::unordered_map<RE::FormID, std::string_view> g_arts;
		bool g_built = false;

		std::string ModelOf(const RE::TESForm* a_w)
		{
			auto* md = a_w ? a_w->As<RE::TESModel>() : nullptr;
			if (!md || !md->GetModel()) return {};
			std::string m = md->GetModel();
			for (auto& c : m) c = c == '/' ? '\\' : static_cast<char>(std::tolower(static_cast<unsigned char>(c)));
			if (m.starts_with("meshes\\")) m.erase(0, 7);
			return m;
		}
		std::string_view ArtFor(const RE::TESForm* a_w, bool a_left)
		{
			if (!a_w) return {};
			if (!g_built) {
				g_built = true;
				auto* dh = RE::TESDataHandler::GetSingleton();
				for (const auto& e : gen::kWeaponFx) {
					if (const auto id = dh->LookupFormID(e.weap, gen::kPlugin)) g_arts[id] = e.model;
				}
				logger::info("weaponfx: {} weapons have their own effect art", g_arts.size());
			}
			// (Noah, Nov 27: the javelin's look follows the spell in its other hand, like the Spellsword's) its art in that element
			if (const int jl = Classes::JavelinLook(a_w, a_left); jl >= 0) {
				static constexpr std::string_view kJav[3] = { "CurseOfAlduin\\wfx\\javelin_fire.nif", "CurseOfAlduin\\wfx\\javelin_frost.nif", "CurseOfAlduin\\wfx\\javelin_shock.nif" };
				return kJav[jl];
			}
			if (const auto it = g_arts.find(a_w->GetFormID()); it != g_arts.end()) return it->second;   // (in either hand: a one-handed weapon of ours in the left wears its look there too)
			// a class weapon: its model changes at every tier, and its look with the tier (and the Spellbound Rapier's with the
			// spell in the other hand) - the art fitted to the model it has now, in the look it wears now
			// (Noah, 2026-11-24: "both left and right claws ... carry the same effect") in the left hand, the claws' left twins:
			// by the model alone (key -2)
			const int key = a_left ? -2 : Classes::HandLookKey();
			if (key == -1) return {};
			const std::string m = ModelOf(a_w);
			if (m.empty()) return {};
			for (const auto& e : gen::kWeaponFxClass) {
				if (e.key == key && e.model == m) return e.art;
			}
			static std::string missed;
			if (!a_left && missed != m + std::to_string(key)) {
				missed = m + std::to_string(key);
				logger::info("weaponfx: no fitted art for {} in look {}", m, key);
			}
			return {};
		}

		RE::NiNode* Host(RE::NiAVObject* a_root, const RE::NiAVObject* a_ours, bool a_left)
		{
			auto* wn = a_root ? a_root->GetObjectByName(a_left ? "SHIELD" : "WEAPON") : nullptr;
			auto* node = wn ? wn->AsNode() : nullptr;
			if (!node) return nullptr;
			// (the weapon's own model hangs under the hand's node: ours goes under the model's own root, beside its geometry - the
			// art is built in that root's space, so a root turned in its file (the scythes') turns ours with it)
			for (auto& ch : node->GetChildren()) {
				if (!ch || ch.get() == a_ours) continue;
				if (auto* n = ch->AsNode()) return n;
			}
			return a_left ? nullptr : node;
		}
	}

	// (Noah, Nov 29: the inventory's model - "if the weapon has animations it should show the animations"; his answer: its look
	// moving on it) the look an item wears, for the inventory's turning model: ours by the weapon, a class weapon's as you hold it
	std::string_view ItemArt(const RE::TESForm* a_w) { return ArtFor(a_w, false); }
	void Pulse() { g_pulseAt = std::chrono::steady_clock::now(); }
	// (Noah, Nov 29: "give it a skyrim magic model like when viewing the fire bolt spell in the base Skyrim UI ... This model animation
	// should apply to ALL spells I have in my mod" - his picks: one per ladder, growing each rung; ours on the other mods' spells too)
	// each spell's Magic menu model, and its effects' (the menu shows whichever it reads), set to ours (tools/spellmenu.py)
	void SpellModels()
	{
		auto* dh = RE::TESDataHandler::GetSingleton();
		if (!dh) return;
		int n = 0, missing = 0;
		for (const auto& e : gen::kSpellMenu) {
			auto* sp = dh->LookupForm<RE::SpellItem>(e.spell, e.plugin);
			auto* model = dh->LookupForm<RE::TESBoundObject>(e.model, gen::kPlugin);
			if (!sp || !model) { ++missing; continue; }
			sp->menuDispObject = model;
			for (auto* eff : sp->effects) {
				if (eff && eff->baseEffect) eff->baseEffect->menuDispObject = model;
			}
			++n;
		}
		logger::info("spell models: {} spells show their own model in the Magic menu ({} not here)", n, missing);
	}
	void CullForTier(RE::NiAVObject* a_obj, const RE::TESForm* a_w)
	{
		auto* p = RE::PlayerCharacter::GetSingleton();
		const bool cls = p && p->GetEquippedObject(false) == a_w && Classes::HandLookKey() >= 0;
		const int t = cls ? Kit::TierOfWeapon(a_w) : -1;
		if (!a_obj || t < 0) return;
		RE::BSVisit::TraverseScenegraphGeometries(a_obj, [&](RE::BSGeometry* g) {
			g->SetAppCulled(!TierShows(g->name.c_str(), t));
			return RE::BSVisit::BSVisitControl::kContinue;
		});
	}

	void Tick()
	{
		auto* p = RE::PlayerCharacter::GetSingleton();
		const bool ok = p && p->Is3DLoaded() && p->AsActorState()->IsWeaponDrawn();
		for (int hand = 0; hand < 2; ++hand) {
			auto* held = ok ? p->GetEquippedObject(hand == 1) : nullptr;
			const auto art = held && held->IsWeapon() ? ArtFor(held, hand == 1) : std::string_view{};
			for (int v = 0; v < 2; ++v) {
				auto& H = g_hung[hand][v];
				auto* root = ok && !art.empty() ? p->Get3D(v == 1) : nullptr;
				auto* host = root ? Host(root, H.obj.get(), hand == 1) : nullptr;
				if (!host) {
					H.Detach();
					continue;
				}
				if (H.path != art) {
					H.Detach();
					H.obj = Gun::LoadModel(std::string(art));
					H.path = std::string(art);
					H.gain = -1.0f, H.shown = -9, H.tipK = 1.0f, H.base.clear();
					if (H.obj) RE::BSVisit::TraverseScenegraphGeometries(H.obj.get(), [&](RE::BSGeometry* g) {
						if (auto* ep = netimmerse_cast<RE::BSEffectShaderProperty*>(g->GetGeometryRuntimeData().shaderProperty.get())) {
							if (auto* m = static_cast<RE::BSEffectShaderMaterial*>(ep->material)) H.base.emplace_back(m, m->baseColor);
						}
						return RE::BSVisit::BSVisitControl::kContinue;
					});
					if (H.obj) logger::info("weaponfx: {} hung on the {} {}-hand weapon", art, v ? "first-person" : "third-person", hand ? "left" : "right");
					else logger::warn("weaponfx: {} could not be loaded", art);
				}
				if (!H.obj) continue;
				// (Noah, Nov 27 workshop: "one look, stronger each tier" - his picks: I faint, II a glowing edge, III full, Legendary
				// brighter still) a class weapon's art at its tier's strength; every other weapon of ours at full
				{
					static constexpr float kTierGain[5] = { 0.9f, 0.9f, 1.0f, 1.0f, 1.35f };   // (Nov 29: the parts shown tell the tiers apart now, not the strength)
					const int lk = hand == 0 ? Classes::HandLookKey() : -1;
					const int t = lk >= 0 ? Kit::TierOfWeapon(held) : -1;
					// (Noah, Nov 29 evening: the Carian Wand's look "gets brighter through the tiers") the wand wears its whole look
					// from Tier I, brighter each tier; every other class weapon shows more of its look each tier
					static constexpr float kRamp[5] = { 0.45f, 0.45f, 0.7f, 1.0f, 1.35f };
					const bool ramp = lk == 1 || lk == 10;
					const float gain = t < 0 ? 1.0f : (ramp ? kRamp : kTierGain)[std::clamp(t, 0, 4)];
					const int shownT = ramp && t >= 1 ? std::max(t, 3) : t;
					if (gain != H.gain) {
						H.gain = gain;
						for (auto& [m, c] : H.base) m->baseColor = RE::NiColorA{ c.red, c.green, c.blue, std::min(1.0f, c.alpha * gain) }, m->baseColorScale = gain > 1.0f ? gain : 1.0f;
					}
					if (shownT != H.shown) {   // (which of its parts this tier shows: every part at full past Tier III; ours only for a class weapon)
						H.shown = shownT;
						RE::BSVisit::TraverseScenegraphGeometries(H.obj.get(), [&](RE::BSGeometry* g) {
							g->SetAppCulled(shownT >= 0 && !TierShows(g->name.c_str(), shownT));
							return RE::BSVisit::BSVisitControl::kContinue;
						});
					}
				}
				// (Noah, Nov 29 evening: the wand's glowing tip "pulses lightly each cast") its star swells and settles with each cast
				{
					using clk = std::chrono::steady_clock;
					const float since = std::chrono::duration<float>(clk::now() - g_pulseAt).count();
					const float k = since < 0.45f ? 1.0f + 0.6f * std::sin(since / 0.45f * 3.1416f) : 1.0f;
					if (std::abs(k - H.tipK) > 0.002f) {
						H.tipK = k;
						RE::BSVisit::TraverseScenegraphGeometries(H.obj.get(), [&](RE::BSGeometry* g) {
							if (std::string_view(g->name.c_str()).find("shell_tip") != std::string_view::npos) g->local.scale = k;
							return RE::BSVisit::BSVisitControl::kContinue;
						});
					}
				}
				if (H.obj->parent != host) {
					H.Detach();
					host->AttachChild(H.obj.get(), true);
					H.obj->local = RE::NiTransform{};
					// (Noah, Nov 27 test: "The mutagen staff effect is not properly on the staffs orb it's lower") the Mutagen Staff's
					// first-person model sits 14 units further up its own length than the one its look was fitted to (set lower in the
					// hand): its look moved up with it
					if (v == 1 && H.path.find("flaskweap_philosopher") != std::string::npos) H.obj->local.translate = { 0.0f, 14.0f, 0.0f };
					RE::NiUpdateData ud;
					H.obj->Update(ud);
				}
			}
		}
	}
}
