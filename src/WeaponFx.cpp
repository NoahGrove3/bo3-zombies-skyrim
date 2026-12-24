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
			// (Dec 4: every look is now one thin edge glint - tools/weaponfx.py GLINT) at every tier; the tiers in its strength
			if (n.starts_with("aura_rim")) return true;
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
			// (Noah, Dec 11, 12:29: "at the head of the javelin there is a gold hue please remove that" - the old element sheets, fitted to
			// the old model) the Spectral Javelin wears no art of this kind: its spectral sheen and ghost-mist are its own model's
			if (Classes::JavelinLook(a_w, a_left) >= 0) return {};
			// (Dec 13: the Necromancer's scythe and the Bonelord's Greatblade - their own looks from his pictures come next; the old staffs' art off)
			if (const std::string m0 = ModelOf(a_w); m0 == "curseofalduin\\classweap\\staff.nif" || m0 == "curseofalduin\\classweap\\soulcaller.nif" || m0 == "curseofalduin\\wonder\\bane.nif") return {};   // (Dec 14: Alduin's Bane from his Picture 1 - its own glow and particles, the old fitted art off)
			// (Dec 20, his test: "the Dragon Slayer katana, it has this weird yellow outline around the blade") every model of ours carries its
			// own look since Dec 15 (lit in the model, its particles grafted in): the old fitted art shells hung over them are never worn again
			if (const std::string m1 = ModelOf(a_w); m1.rfind("curseofalduin\\", 0) == 0) return {};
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

		// ---------------------------------------------------------------- the swing's trail
		// (Noah, Dec 4: "really good weapon trail effects made for each weapon type" - his picks: the class, Tablet, relic and wonder
		// weapons; a clean blade ribbon, a smooth arc the width of the blade following the edge's path and fading in about a quarter
		// second; every swing, light short, heavy longer and brighter) a ribbon in the look's own colour (tools/weapontrail.py:
		// wtrail_<colour>.nif, sixteen bones, newest first) hung in the scene; each frame of a swing the blade's edge - from its
		// base to its tip, the two marks its look carries (WT_Base / WT_Tip) - is kept, and the bones are put where it was, so the
		// ribbon is the surface the edge swept. How much of the blade sweeps it, and how long it lasts, by the weapon's kind.
		constexpr int kTB = 16;
		struct Smp { float t; RE::NiPoint3 a, b; bool on; };
		struct Trail
		{
			RE::NiPointer<RE::NiAVObject> obj;
			std::string col;
			RE::NiAVObject* bone[kTB]{};
			std::vector<RE::BSEffectShaderMaterial*> mats;
			std::deque<Smp> h;
			float bright = -1.0f;
			void Detach()
			{
				if (obj && obj->parent) obj->parent->DetachChild2(obj.get());
			}
		};
		Trail g_trail[2];
		float g_clock = 0.0f;

		std::string PaletteOf(RE::NiAVObject* a_art)
		{
			std::string col;
			if (!a_art) return col;
			RE::BSVisit::TraverseScenegraphGeometries(a_art, [&](RE::BSGeometry* g) {
				auto* ep = netimmerse_cast<RE::BSEffectShaderProperty*>(g->GetGeometryRuntimeData().shaderProperty.get());
				auto* m = ep ? static_cast<RE::BSEffectShaderMaterial*>(ep->material) : nullptr;
				if (m && m->greyscaleTexturePath.c_str()) {
					std::string p = m->greyscaleTexturePath.c_str();
					for (auto& c : p) c = static_cast<char>(std::tolower(static_cast<unsigned char>(c)));
					if (const auto i = p.rfind("pal_"); i != std::string::npos) {
						const auto j = p.find(".dds", i);
						col = p.substr(i + 4, j == std::string::npos ? std::string::npos : j - i - 4);
						return RE::BSVisit::BSVisitControl::kStop;
					}
				}
				return RE::BSVisit::BSVisitControl::kContinue;
			});
			return col;
		}

		// how much of the blade sweeps the ribbon (from its base 0 to its tip 1) and how long a light and a heavy swing's lasts
		struct Kind { float from, to, light, heavy; };
		Kind KindOf(const RE::TESObjectWEAP* a_w)
		{
			using T = RE::WEAPON_TYPE;
			switch (a_w ? a_w->GetWeaponType() : T::kStaff) {
			case T::kOneHandDagger: return { 0.30f, 1.0f, 0.10f, 0.20f };   // (short and quick)
			case T::kOneHandSword: return { 0.25f, 1.0f, 0.14f, 0.26f };    // (the rapier: the length of the blade)
			case T::kOneHandAxe:
			case T::kOneHandMace: return { 0.62f, 1.0f, 0.12f, 0.24f };     // (the head alone)
			case T::kTwoHandSword: return { 0.20f, 1.0f, 0.16f, 0.30f };    // (the quarterstaves and great blades: wide, long)
			case T::kTwoHandAxe: return { 0.55f, 1.0f, 0.16f, 0.30f };      // (the scythes' and hammers' heads)
			case T::kHandToHandMelee: return { 0.0f, 1.0f, 0.10f, 0.20f };  // (the claws)
			default: return { 0.0f, 0.0f, 0.0f, 0.0f };                     // (bows, crossbows, casting staves: no swing)
			}
		}

		void TrailTick(int a_hand, const RE::TESForm* a_held, RE::NiAVObject* a_art, float a_dt, int a_tier)
		{
			auto& T = g_trail[a_hand];
			// (Noah, Dec 5: "I want to remove the blade swing trails and just use the Skyrim ones") ours taken down - Precision's
			// own trail follows every swing
			if (constexpr bool kOurTrails = false; !kOurTrails) {
				T.h.clear();
				T.Detach();
				(void)a_held, (void)a_art, (void)a_dt, (void)a_tier;
				return;
			}
			const auto* w = a_held ? a_held->As<RE::TESObjectWEAP>() : nullptr;
			const Kind K = KindOf(w);
			auto* wb = a_art ? a_art->GetObjectByName("WT_Base") : nullptr;
			auto* wt = a_art ? a_art->GetObjectByName("WT_Tip") : nullptr;
			if (!wb || !wt || K.to <= 0.0f) {
				T.h.clear();
				T.Detach();
				return;
			}
			const std::string col = PaletteOf(a_art);
			if (col.empty()) {
				T.Detach();
				return;
			}
			if (T.col != col || !T.obj) {
				T.Detach();
				T.obj = Gun::LoadModel("CurseOfAlduin\\wfx\\wtrail_" + col + ".nif");
				T.col = col, T.mats.clear(), T.bright = -1.0f;
				if (!T.obj) {
					logger::warn("weaponfx: the {} trail could not be loaded", col);
					return;
				}
				for (int k = 0; k < kTB; ++k) T.bone[k] = T.obj->GetObjectByName(fmt::format("WT{}", k).c_str());
				RE::BSVisit::TraverseScenegraphGeometries(T.obj.get(), [&](RE::BSGeometry* g) {
					auto* ep = netimmerse_cast<RE::BSEffectShaderProperty*>(g->GetGeometryRuntimeData().shaderProperty.get());
					if (auto* m = ep ? static_cast<RE::BSEffectShaderMaterial*>(ep->material) : nullptr) T.mats.push_back(m);
					return RE::BSVisit::BSVisitControl::kContinue;
				});
				logger::info("weaponfx: the {} swing trail on the {}-hand weapon", col, a_hand ? "left" : "right");
			}
			auto& st = RE::BSShaderManager::State::GetSingleton();
			RE::NiNode* scene = st.shadowSceneNode[0];
			if (!scene) return;
			if (T.obj->parent != scene) {
				T.Detach();
				scene->AttachChild(T.obj.get(), true);
			}
			// (the root where the world is: its bones are then in world space)
			{
				const auto& pw = scene->world;
				const RE::NiMatrix3 inv = pw.rotate.Transpose();
				T.obj->local.rotate = inv;
				T.obj->local.translate = (inv * (RE::NiPoint3{} - pw.translate)) / std::max(0.0001f, pw.scale);
				T.obj->local.scale = 1.0f / std::max(0.0001f, pw.scale);
			}
			// the swing: an attack under way (wind-up to follow-through) - a heavy when the attack is a power attack
			auto* p = RE::PlayerCharacter::GetSingleton();
			const auto as = p->AsActorState()->GetAttackState();
			const bool swing = as == RE::ATTACK_STATE_ENUM::kSwing || as == RE::ATTACK_STATE_ENUM::kHit || as == RE::ATTACK_STATE_ENUM::kFollowThrough;
			bool heavy = false;
			if (auto* proc = p->GetActorRuntimeData().currentProcess; proc && proc->high && proc->high->attackData) {
				heavy = proc->high->attackData->data.flags.any(RE::AttackData::AttackFlag::kPowerAttack);
			}
			const RE::NiPoint3 b0 = wb->world.translate, t0 = wt->world.translate;
			const RE::NiPoint3 a = b0 + (t0 - b0) * K.from, b = b0 + (t0 - b0) * K.to;
			g_clock += a_dt;
			T.h.push_front({ g_clock, a, b, swing });
			const float life = heavy ? K.heavy : K.light;
			while (T.h.size() > 2 && g_clock - T.h.back().t > 0.5f) T.h.pop_back();
			// each bone one moment back along the ribbon's life (life / 15 apart), the blade's edge where it was then
			auto at = [&](float back, RE::NiPoint3& A, RE::NiPoint3& B, bool& on) {
				const float want = g_clock - back;
				for (size_t i = 0; i + 1 < T.h.size(); ++i) {
					const auto& n = T.h[i];
					const auto& o = T.h[i + 1];
					if (o.t <= want) {
						const float k = (want - o.t) / std::max(1e-5f, n.t - o.t);
						A = o.a + (n.a - o.a) * k, B = o.b + (n.b - o.b) * k, on = n.on && o.on;
						return true;
					}
				}
				return false;
			};
			int lit = 0;
			for (int k = 0; k < kTB; ++k) {
				auto* bone = T.bone[k];
				if (!bone) continue;
				RE::NiPoint3 A = a, B = b;
				bool on = false;
				const bool have = at(life * k / float(kTB - 1), A, B, on);
				RE::NiPoint3 X = B - A;
				const float len = X.Length();
				if (!have || !on || len < 1.0f) {
					bone->local.scale = 0.0f;   // (no swing then: that stretch of the ribbon is nothing)
				} else {
					X.Unitize();
					// Y: the way the edge was moving (the ribbon runs back along it); Z across both
					RE::NiPoint3 A2, B2;
					bool on2;
					RE::NiPoint3 Y = { 0, 0, 1 };
					if (at(life * (k + 0.5f) / float(kTB - 1), A2, B2, on2)) Y = (A + B) * 0.5f - (A2 + B2) * 0.5f;
					Y = Y - X * Y.Dot(X);
					if (Y.Length() < 1e-3f) Y = X.Cross({ 0, 0, 1 });
					Y.Unitize();
					const RE::NiPoint3 Z = X.Cross(Y);
					RE::NiMatrix3 R;
					R.entry[0][0] = X.x, R.entry[1][0] = X.y, R.entry[2][0] = X.z;
					R.entry[0][1] = Y.x, R.entry[1][1] = Y.y, R.entry[2][1] = Y.z;
					R.entry[0][2] = Z.x, R.entry[1][2] = Z.y, R.entry[2][2] = Z.z;
					bone->local.rotate = R;
					bone->local.translate = (A + B) * 0.5f;
					bone->local.scale = len;
					++lit;
				}
			}
			// how bright: a heavy brighter; the tiers as the glint (a class weapon's), every other weapon of ours at full
			static constexpr float kTierK[5] = { 0.55f, 0.55f, 0.75f, 1.0f, 1.3f };
			const float bright = lit < 2 ? 0.0f : (heavy ? 1.5f : 1.0f) * (a_tier < 0 ? 1.0f : kTierK[std::clamp(a_tier, 0, 4)]);
			if (std::abs(bright - T.bright) > 0.01f) {
				T.bright = bright;
				for (auto* m : T.mats) m->baseColorScale = bright;
			}
			RE::NiUpdateData ud;
			ud.time = 0.0f;
			T.obj->Update(ud);
		}

		RE::NiNode* Host(RE::NiAVObject* a_root, const RE::NiAVObject* a_ours, bool a_left)
		{
			auto* wn = a_root ? a_root->GetObjectByName(a_left ? "SHIELD" : "WEAPON") : nullptr;
			auto* node = wn ? wn->AsNode() : nullptr;
			if (!node) return nullptr;
			// (the weapon's own model hangs under the hand's node: ours goes under the model's own root, beside its geometry - the
			// art is built in that root's space, so a root turned in its file (the scythes') turns ours with it)
			for (auto& ch : node->GetChildren()) {
				if (!ch || ch.get() == a_ours || std::string_view(ch->name.c_str()) == "CoatLook") continue;   // (a poison coat's blade beside it is not the weapon)
				if (auto* n = ch->AsNode()) return n;
			}
			return a_left ? nullptr : node;
		}

		// ---------------------------------------------------------------- the blade's own particles
		// (Noah, Dec 14, 19:17: "It should be 3D and come from the weapon's blade. But not hard attached. So if you could imagine a sword
		// blade on fire, the flames would be moving like fire does with hyper-realistic physics") a weapon built with emitter nodes
		// (tools/outlineweapon.py emitters=True: EME_ its edges and point, EMC_ its glowing cracks, eyes and gem) sheds particles from
		// them every frame into the world - pools of small camera-facing cards (tools/bladeemit.py pe_ember / pe_flame / pe_smoke), each
		// moved here on its own: born where the blade is now, then rising, slowing, wandering, cooling and fading by itself, so a swing
		// leaves its fire and embers behind it. Calm when you're out of a fight, flaring in one (the Dec 1 art direction).
		struct Style
		{
			int         kind;                 // 0 spark, 1 flame (Skyrim's fire), 2 smoke (alpha), 3 mist (its light added)
			int         minTier;              // a class weapon shows it from this tier (Base 0 .. Legendary 3); wonders show all
			float       idle, fight;          // births a second
			float       edgeShare;            // the share born on the edges (the rest in the glowing cracks)
			float       life0, life1;         // seconds
			float       size0, size1;         // its size at birth (units), its size at the end (a multiple)
			float       up0, up1, side;       // first speed up, and sideways
			float       lift, drag, wander;   // buoyancy, slowing, turbulence
			float       alpha, bright;        // peak opacity, light
			float       c0[3], c1[3];         // its colour at birth and at the end
		};
		struct Spec { const char* model; int n; Style s[4]; };
		// (Dec 14: every weapon's look shed off its own blade - the board's previews play these same numbers, tools/emitpreview.py STYLES)
		constexpr Spec kSpecs[] = {
			// Alduin's Bane (his Picture 1: "the ember cracks, the smoke and embers") fire licking off its edges, embers spitting from its
			// cracks, eyes and gem, a thin ash smoke rising off it all
			{ "curseofalduin\\wonder\\bane.nif", 3, {
				{ 0, 0, 16.0f, 42.0f, 0.35f, 0.6f, 1.4f, 1.71f, 0.4f, 25.0f, 60.0f, 14.0f, 45.0f, 1.4f, 70.0f, 1.0f, 2.6f, { 1.0f, 0.9f, 0.55f }, { 0.6f, 0.08f, 0.02f } },
				{ 1, 0, 12.0f, 38.0f, 0.7f, 0.22f, 0.45f, 2.6f, 0.55f, 45.0f, 75.0f, 8.0f, 30.0f, 3.0f, 25.0f, 0.85f, 1.3f, { 1.0f, 1.0f, 1.0f }, { 1.0f, 1.0f, 1.0f } },
				{ 2, 0, 2.5f, 7.0f, 0.5f, 1.2f, 2.0f, 3.0f, 2.2f, 18.0f, 30.0f, 6.0f, 10.0f, 1.0f, 12.0f, 0.14f, 1.0f, { 1.0f, 0.42f, 0.1f }, { 0.55f, 0.12f, 0.03f } } } },   // (Dec 15, 20:57: the wisps the colour of its cracks' fire)
			// the Herbalist's Sickle (acid; his picture = Base): Tier I acid motes drifting off the green edge, Tier II + acid vapour,
			// Legendary + bright acid sparks spitting off it
			{ "curseofalduin\\classweap\\sickle.nif", 3, {
				{ 0, 1, 10.0f, 24.0f, 0.75f, 0.8f, 1.6f, 1.71f, 0.5f, 6.0f, 14.0f, 6.0f, 10.0f, 2.0f, 30.0f, 0.9f, 2.6f, { 0.75f, 1.0f, 0.4f }, { 0.1f, 0.45f, 0.05f } },
				{ 3, 2, 8.4f, 19.6f, 0.75f, 1.0f, 1.8f, 3.2f, 2.4f, 8.0f, 16.0f, 4.0f, 6.0f, 1.5f, 18.0f, 0.62f, 1.8f, { 0.35f, 0.9f, 0.25f }, { 0.08f, 0.3f, 0.06f } },
				{ 0, 3, 8.0f, 22.0f, 0.5f, 0.4f, 0.8f, 0.95f, 0.4f, 20.0f, 40.0f, 14.0f, 20.0f, 2.0f, 50.0f, 1.0f, 2.6f, { 1.0f, 1.0f, 0.6f }, { 0.3f, 0.9f, 0.2f } } } },
			// the Necromancer's Scythe (his picture = Legendary): Tier II violet shadow mist off the blade, Legendary + cold violet motes
			{ "curseofalduin\\classweap\\staff.nif", 2, {
				{ 3, 2, 11.2f, 25.2f, 0.7f, 1.2f, 2.2f, 4.0f, 2.6f, 6.0f, 14.0f, 5.0f, 4.0f, 1.2f, 20.0f, 0.75f, 1.8f, { 0.55f, 0.25f, 1.0f }, { 0.15f, 0.04f, 0.3f } },
				{ 0, 3, 8.0f, 20.0f, 0.5f, 0.8f, 1.6f, 1.71f, 0.4f, 8.0f, 18.0f, 8.0f, 8.0f, 1.6f, 35.0f, 0.9f, 2.6f, { 0.9f, 0.75f, 1.0f }, { 0.4f, 0.1f, 0.8f } } } },
			// Bonelord's Greatblade (a wonder: all of it, always - calm at rest, flaring in a fight)
			{ "curseofalduin\\classweap\\soulcaller.nif", 2, {
				{ 3, 0, 12.6f, 30.8f, 0.65f, 1.3f, 2.4f, 4.5f, 2.6f, 6.0f, 14.0f, 5.0f, 4.0f, 1.2f, 20.0f, 0.75f, 1.8f, { 0.55f, 0.25f, 1.0f }, { 0.15f, 0.04f, 0.3f } },
				{ 0, 0, 7.0f, 18.0f, 0.5f, 0.8f, 1.6f, 1.71f, 0.4f, 8.0f, 18.0f, 8.0f, 8.0f, 1.6f, 35.0f, 0.9f, 2.6f, { 0.9f, 0.75f, 1.0f }, { 0.4f, 0.1f, 0.8f } } } },
			// the Dragon Slayer (Noah, Dec 15: "needs a weapon effect animation like the other legendary weapons") its golden fire: small
			// tongues of flame licking off its keen edge, golden embers rising from its glowing letters
			// (Noah, Dec 15: "The dragon slayer sword also needs better weapon visual effects") holy gold: a dense spray of golden sparks
			// off its edges, a gold haze of light rolling off the whole blade, and bright points of light glinting along its engravings
			{ "curseofalduin\\slayer\\dragonslayer.nif", 3, {
				{ 0, 0, 22.0f, 55.0f, 0.55f, 0.6f, 1.3f, 1.7f, 0.4f, 22.0f, 55.0f, 14.0f, 40.0f, 1.5f, 60.0f, 1.0f, 2.6f, { 1.0f, 0.95f, 0.6f }, { 0.95f, 0.55f, 0.08f } },
				{ 3, 0, 12.0f, 28.0f, 0.8f, 0.9f, 1.5f, 3.0f, 2.2f, 8.0f, 18.0f, 5.0f, 8.0f, 1.4f, 18.0f, 0.5f, 1.6f, { 1.0f, 0.85f, 0.4f }, { 0.6f, 0.35f, 0.05f } },
				{ 5, 0, 6.0f, 16.0f, 0.2f, 0.25f, 0.4f, 3.2f, 0.3f, 2.0f, 6.0f, 2.0f, 0.0f, 2.0f, 4.0f, 1.0f, 2.8f, { 1.0f, 1.0f, 0.85f }, { 1.0f, 0.75f, 0.25f } } } },
			// the Spectral Javelin (a wonder; "ethereal and magical but not overwhelming"): pale ghost wisps and fine motes off its head and
			// butt spike only, never the shaft
			{ "curseofalduin\\wyrmspine\\wyrmspine.nif", 2, {
				{ 3, 0, 11.2f, 25.2f, 0.8f, 0.8f, 1.4f, 2.8f, 2.4f, 4.0f, 10.0f, 4.0f, 3.0f, 1.6f, 16.0f, 0.56f, 1.8f, { 0.6f, 0.85f, 1.0f }, { 0.2f, 0.35f, 0.6f } },
				{ 0, 0, 10.0f, 22.0f, 0.6f, 0.6f, 1.2f, 1.52f, 0.4f, 6.0f, 14.0f, 6.0f, 6.0f, 1.8f, 30.0f, 0.9f, 2.6f, { 0.92f, 0.98f, 1.0f }, { 0.35f, 0.65f, 1.0f } } } },
			// (Noah, Dec 15: "make them all as good as the ones currently shown in the other previews") the Tablet's and the Dragon
			// Priests' weapons: each its own element shed off its striking part (tools/addemitters.py --spread)
			// the Gravebell Mace (its toll stuns): faint brass motes humming off the bell, a thin pale ring-dust
			// the Dwemer Piston Lance (Dec 15, from his picture #21; "the steam on the Dwemer spear should be an effect not part of the model"): steam
			// venting from its two piston valves (EMC_ nodes on them), fine brass sparks off its spearhead
			{ "curseofalduin\\tablet\\pistonlance.nif", 2, {
				{ 3, 0, 5.0f, 14.0f, 0.0f, 0.7f, 1.4f, 2.0f, 3.2f, 14.0f, 30.0f, 22.0f, 12.0f, 1.8f, 26.0f, 0.5f, 1.2f, { 0.92f, 0.92f, 0.9f }, { 0.5f, 0.5f, 0.49f } },
				{ 0, 0, 3.0f, 10.0f, 1.0f, 0.3f, 0.6f, 1.2f, 0.3f, 14.0f, 30.0f, 14.0f, -60.0f, 1.6f, 40.0f, 0.9f, 2.4f, { 1.0f, 0.85f, 0.5f }, { 0.7f, 0.4f, 0.1f } } } },
			// Whisper Edge (Dec 15, from his picture #25): a thin violet shadow off its blade, dim motes from its veins
			{ "curseofalduin\\tablet\\whisperedge.nif", 2, {
				{ 3, 0, 7.0f, 18.0f, 0.7f, 0.9f, 1.6f, 2.4f, 2.4f, 4.0f, 10.0f, 4.0f, 3.0f, 1.4f, 16.0f, 0.55f, 1.6f, { 0.5f, 0.25f, 0.9f }, { 0.12f, 0.04f, 0.25f } },
				{ 0, 0, 4.0f, 12.0f, 0.3f, 0.6f, 1.2f, 1.4f, 0.4f, 6.0f, 14.0f, 6.0f, 8.0f, 1.6f, 30.0f, 0.9f, 2.4f, { 0.85f, 0.7f, 1.0f }, { 0.35f, 0.1f, 0.75f } } } },
			// the wands from his pictures (Dec 15): the Carian Wand's blue motes drifting round its crystal; the Wandering Star's gold sparks off
			// its star (the Catalyst Wand's six brews glow in its ball, as pictured - no particles)
			{ "curseofalduin\\classweap\\wand.nif", 1, {
				{ 0, 0, 7.0f, 18.0f, 0.5f, 0.8f, 1.6f, 1.2f, 0.3f, 3.0f, 8.0f, 8.0f, 4.0f, 1.8f, 40.0f, 0.9f, 2.4f, { 0.7f, 0.85f, 1.0f }, { 0.2f, 0.4f, 1.0f } } } },
			{ "curseofalduin\\tablet\\wanderstar.nif", 1, {
				{ 0, 0, 8.0f, 20.0f, 0.5f, 0.6f, 1.3f, 1.3f, 0.3f, 4.0f, 10.0f, 10.0f, 2.0f, 1.6f, 40.0f, 0.9f, 2.6f, { 1.0f, 0.95f, 0.7f }, { 1.0f, 0.65f, 0.15f } } } },
			{ "curseofalduin\\tablet\\gravebell.nif", 2, {
				{ 0, 0, 5.0f, 14.0f, 0.7f, 0.6f, 1.2f, 1.5f, 0.4f, 6.0f, 14.0f, 6.0f, 8.0f, 1.6f, 30.0f, 0.9f, 2.6f, { 1.0f, 0.9f, 0.6f }, { 0.6f, 0.45f, 0.2f } },
				{ 3, 0, 3.0f, 8.0f, 0.7f, 1.0f, 1.8f, 2.2f, 2.0f, 5.0f, 12.0f, 4.0f, 4.0f, 1.2f, 18.0f, 0.35f, 1.8f, { 0.75f, 0.7f, 0.6f }, { 0.3f, 0.28f, 0.24f } } } },
			// the Riverstone Halberd (river water): drops of water falling off the stone head, a little spray mist
			{ "curseofalduin\\tablet\\riverstone.nif", 2, {
				{ 0, 0, 6.0f, 16.0f, 0.7f, 0.6f, 1.2f, 1.2f, 0.7f, -4.0f, 2.0f, 6.0f, -140.0f, 0.6f, 6.0f, 0.9f, 1.6f, { 0.85f, 0.95f, 1.0f }, { 0.35f, 0.55f, 0.75f } },
				{ 3, 0, 3.0f, 9.0f, 0.7f, 1.0f, 1.8f, 2.4f, 2.2f, 5.0f, 12.0f, 4.0f, 4.0f, 1.2f, 18.0f, 0.4f, 1.8f, { 0.7f, 0.85f, 0.95f }, { 0.3f, 0.45f, 0.6f } } } },
			// the Rimewick Quarterstaff (frost; its two heads only): frost mist off the iron heads, ice motes from the lantern glass
			{ "curseofalduin\\tablet\\lanternwick.nif", 2, {
				{ 3, 0, 8.0f, 20.0f, 0.8f, 1.0f, 1.8f, 2.4f, 2.4f, 5.0f, 12.0f, 4.0f, -3.0f, 1.2f, 18.0f, 0.6f, 1.8f, { 0.7f, 0.88f, 1.0f }, { 0.25f, 0.4f, 0.6f } },
				{ 0, 0, 5.0f, 12.0f, 0.3f, 0.6f, 1.2f, 1.5f, 0.4f, 6.0f, 14.0f, 6.0f, 8.0f, 1.6f, 30.0f, 0.9f, 2.6f, { 0.95f, 1.0f, 1.0f }, { 0.45f, 0.7f, 1.0f } } } },
			// the Eclipse Edge (frost and sun by turns): frost mist and golden sun motes off the blade together
			{ "curseofalduin\\tablet\\eclipse.nif", 2, {
				{ 3, 0, 8.0f, 20.0f, 0.7f, 1.0f, 1.8f, 2.6f, 2.4f, 5.0f, 12.0f, 4.0f, 4.0f, 1.2f, 18.0f, 0.5f, 1.8f, { 0.65f, 0.85f, 1.0f }, { 0.2f, 0.35f, 0.6f } },
				{ 0, 0, 6.0f, 16.0f, 0.7f, 0.6f, 1.2f, 1.5f, 0.4f, 6.0f, 14.0f, 6.0f, 8.0f, 1.6f, 30.0f, 0.9f, 2.6f, { 1.0f, 0.92f, 0.6f }, { 0.9f, 0.5f, 0.1f } } } },
			// the Bonereaper (the dead rise for you): pale grave mist off the bone blade, bone shards drifting down
			{ "curseofalduin\\reapers\\skeleton.nif", 2, {
				{ 3, 0, 8.0f, 20.0f, 0.7f, 1.0f, 1.8f, 3.0f, 2.4f, 5.0f, 12.0f, 4.0f, 4.0f, 1.2f, 18.0f, 0.5f, 1.8f, { 0.75f, 0.85f, 0.7f }, { 0.25f, 0.3f, 0.22f } },
				{ 4, 0, 3.0f, 9.0f, 0.8f, 0.6f, 1.1f, 1.2f, 0.5f, 4.0f, 10.0f, 6.0f, -20.0f, 1.4f, 10.0f, 0.9f, 1.8f, { 0.95f, 0.93f, 0.85f }, { 0.6f, 0.56f, 0.48f } } } },
			// the Wyrmtooth Scythe (bleeding): dark blood drops falling off the teeth
			{ "curseofalduin\\reapers\\dragonteeth.nif", 1, {
				{ 0, 0, 5.0f, 14.0f, 0.7f, 0.6f, 1.2f, 1.1f, 0.8f, -4.0f, 2.0f, 6.0f, -140.0f, 0.6f, 6.0f, 0.9f, 1.2f, { 0.75f, 0.05f, 0.04f }, { 0.3f, 0.0f, 0.0f } } } },
			// Voice of the Mountain (the Thu'um): pale wind wisps torn off the stone head, fine grit blown with it
			{ "curseofalduin\\tablet\\fushammer.nif", 2, {
				{ 3, 0, 8.0f, 20.0f, 0.7f, 1.0f, 1.8f, 2.8f, 2.6f, 5.0f, 12.0f, 30.0f, 4.0f, 1.2f, 40.0f, 0.45f, 1.8f, { 0.88f, 0.92f, 0.95f }, { 0.45f, 0.5f, 0.55f } },
				{ 0, 0, 4.0f, 12.0f, 0.7f, 0.6f, 1.2f, 1.5f, 0.4f, 6.0f, 14.0f, 24.0f, 8.0f, 1.6f, 30.0f, 0.9f, 1.4f, { 0.85f, 0.82f, 0.75f }, { 0.4f, 0.38f, 0.34f } } } },
			// Soulrender (souls): blue soul wisps rising from the cracked gem, cold motes off the ebony
			{ "curseofalduin\\tablet\\soulrender.nif", 2, {
				{ 3, 0, 8.0f, 20.0f, 0.2f, 1.0f, 1.8f, 2.2f, 2.4f, 5.0f, 12.0f, 4.0f, 4.0f, 1.2f, 18.0f, 0.6f, 1.8f, { 0.55f, 0.7f, 1.0f }, { 0.15f, 0.2f, 0.55f } },
				{ 0, 0, 5.0f, 14.0f, 0.6f, 0.6f, 1.2f, 1.5f, 0.4f, 6.0f, 14.0f, 6.0f, 8.0f, 1.6f, 30.0f, 0.9f, 2.6f, { 0.8f, 0.9f, 1.0f }, { 0.3f, 0.4f, 1.0f } } } },
			// the Mace of the Bound (Molag Bal's violet brand): violet shadow mist off the spiked head, violet motes
			{ "curseofalduin\\tablet\\bound.nif", 2, {
				{ 3, 0, 8.0f, 20.0f, 0.7f, 1.0f, 1.8f, 2.8f, 2.6f, 5.0f, 12.0f, 4.0f, 4.0f, 1.2f, 18.0f, 0.6f, 1.8f, { 0.55f, 0.25f, 1.0f }, { 0.15f, 0.04f, 0.3f } },
				{ 0, 0, 6.0f, 16.0f, 0.7f, 0.6f, 1.2f, 1.5f, 0.4f, 6.0f, 14.0f, 6.0f, 8.0f, 1.6f, 30.0f, 0.9f, 2.6f, { 0.9f, 0.75f, 1.0f }, { 0.4f, 0.1f, 0.8f } } } },
			// the Giant's Toe Club (earth): dust shaken off the bone and rope, a few grit specks falling
			{ "curseofalduin\\tablet\\giantclub.nif", 2, {
				{ 2, 0, 3.0f, 10.0f, 0.7f, 1.0f, 1.8f, 2.6f, 2.4f, 5.0f, 12.0f, 4.0f, -2.0f, 1.2f, 18.0f, 0.3f, 1.8f, { 0.55f, 0.48f, 0.38f }, { 0.35f, 0.3f, 0.24f } },
				{ 0, 0, 3.0f, 10.0f, 0.7f, 0.6f, 1.2f, 1.5f, 0.4f, -2.0f, 4.0f, 6.0f, -90.0f, 1.6f, 30.0f, 0.9f, 1.0f, { 0.6f, 0.52f, 0.4f }, { 0.35f, 0.3f, 0.24f } } } },
			// the Jailor's Keyhammer (shackles): cold grey-blue spectral motes off the iron head
			{ "curseofalduin\\priests\\vahlok_keyhammer.nif", 2, {
				{ 0, 0, 5.0f, 14.0f, 0.7f, 0.6f, 1.2f, 1.5f, 0.4f, 6.0f, 14.0f, 6.0f, 8.0f, 1.6f, 30.0f, 0.9f, 2.6f, { 0.75f, 0.85f, 1.0f }, { 0.3f, 0.38f, 0.55f } },
				{ 3, 0, 2.0f, 6.0f, 0.7f, 1.0f, 1.8f, 2.2f, 2.0f, 5.0f, 12.0f, 4.0f, 4.0f, 1.2f, 18.0f, 0.35f, 1.8f, { 0.6f, 0.68f, 0.8f }, { 0.25f, 0.28f, 0.35f } } } },
			// the Mistblade (blinding fog): white fog rolling off the blade
			{ "curseofalduin\\priests\\nahkriin_mistblade.nif", 2, {
				{ 3, 0, 10.0f, 24.0f, 0.7f, 1.0f, 1.8f, 3.0f, 2.8f, 1.0f, 5.0f, 4.0f, -2.0f, 1.2f, 18.0f, 0.5f, 1.8f, { 0.92f, 0.94f, 0.96f }, { 0.5f, 0.52f, 0.55f } },
				{ 0, 0, 3.0f, 8.0f, 0.7f, 0.6f, 1.2f, 1.5f, 0.4f, 6.0f, 14.0f, 6.0f, 8.0f, 1.6f, 30.0f, 0.9f, 2.6f, { 1.0f, 1.0f, 1.0f }, { 0.6f, 0.65f, 0.7f } } } },
			// the Windcutter (wind): pale cyan wind wisps streaming off the edge, fine motes from its runes
			{ "curseofalduin\\priests\\volsung_windcutter.nif", 2, {
				{ 3, 0, 8.0f, 20.0f, 0.7f, 1.0f, 1.8f, 2.6f, 2.6f, 5.0f, 12.0f, 30.0f, 4.0f, 1.2f, 40.0f, 0.45f, 1.8f, { 0.75f, 0.92f, 1.0f }, { 0.3f, 0.45f, 0.55f } },
				{ 0, 0, 5.0f, 14.0f, 0.4f, 0.6f, 1.2f, 1.5f, 0.4f, 6.0f, 14.0f, 20.0f, 8.0f, 1.6f, 30.0f, 0.9f, 2.6f, { 0.85f, 0.97f, 1.0f }, { 0.35f, 0.65f, 0.85f } } } },
			// the Glacier Greatsword (freezing): frost mist sinking off the ice blade, ice shards falling
			{ "curseofalduin\\priests\\zahkriisos_greatsword.nif", 2, {
				{ 3, 0, 8.0f, 20.0f, 0.7f, 1.0f, 1.8f, 3.0f, 2.6f, 1.0f, 5.0f, 4.0f, -4.0f, 1.2f, 18.0f, 0.6f, 1.8f, { 0.7f, 0.88f, 1.0f }, { 0.25f, 0.4f, 0.6f } },
				{ 4, 0, 4.0f, 12.0f, 0.8f, 0.6f, 1.1f, 1.2f, 0.5f, 4.0f, 10.0f, 6.0f, -20.0f, 1.4f, 10.0f, 0.9f, 1.8f, { 0.85f, 0.95f, 1.0f }, { 0.45f, 0.7f, 1.0f } } } },
			// the Storm Blade (lightning): blue-white sparks snapping off the edge and the guard's bolts
			{ "curseofalduin\\priests\\otar_stormblade.nif", 1, {
				{ 0, 0, 8.0f, 26.0f, 0.7f, 0.15f, 0.35f, 1.2f, 0.3f, 20.0f, 50.0f, 40.0f, 0.0f, 3.0f, 120.0f, 0.9f, 3.0f, { 0.85f, 0.92f, 1.0f }, { 0.3f, 0.5f, 1.0f } } } },
			// the Sacrifice Knife (poison): green poison vapour off the obsidian, sick green motes
			{ "curseofalduin\\priests\\rahgot_dagger.nif", 2, {
				{ 3, 0, 8.0f, 20.0f, 0.7f, 1.0f, 1.8f, 2.2f, 2.4f, 5.0f, 12.0f, 4.0f, 4.0f, 1.2f, 18.0f, 0.55f, 1.8f, { 0.4f, 0.85f, 0.25f }, { 0.1f, 0.3f, 0.06f } },
				{ 0, 0, 5.0f, 12.0f, 0.7f, 0.6f, 1.2f, 1.5f, 0.4f, 6.0f, 14.0f, 6.0f, 8.0f, 1.6f, 30.0f, 0.9f, 2.6f, { 0.75f, 1.0f, 0.4f }, { 0.1f, 0.45f, 0.05f } } } },
			// the Grief Blade (a wail): pale grieving wisps off the blade, motes from its crystal
			{ "curseofalduin\\priests\\krosis_griefblade.nif", 2, {
				{ 3, 0, 8.0f, 20.0f, 0.7f, 1.0f, 1.8f, 2.6f, 2.4f, 5.0f, 12.0f, 4.0f, 4.0f, 1.2f, 18.0f, 0.45f, 1.8f, { 0.8f, 0.78f, 0.95f }, { 0.3f, 0.28f, 0.45f } },
				{ 0, 0, 5.0f, 12.0f, 0.5f, 0.6f, 1.2f, 1.5f, 0.4f, 6.0f, 14.0f, 6.0f, 8.0f, 1.6f, 30.0f, 0.9f, 2.6f, { 0.95f, 0.92f, 1.0f }, { 0.55f, 0.5f, 0.85f } } } },
			// the Sealbreaker (green; armour shattered): stone grit and green motes off the axe head and its seal
			{ "curseofalduin\\priests\\hevnoraak_sealbreaker.nif", 2, {
				{ 0, 0, 6.0f, 16.0f, 0.6f, 0.6f, 1.2f, 1.5f, 0.4f, 6.0f, 14.0f, 6.0f, 8.0f, 1.6f, 30.0f, 0.9f, 2.6f, { 0.6f, 1.0f, 0.5f }, { 0.1f, 0.5f, 0.1f } },
				{ 2, 0, 2.0f, 7.0f, 0.7f, 1.0f, 1.8f, 2.4f, 2.2f, 5.0f, 12.0f, 4.0f, 4.0f, 1.2f, 18.0f, 0.3f, 1.8f, { 0.5f, 0.55f, 0.45f }, { 0.3f, 0.32f, 0.28f } } } },
			// Nightcaller's Scythe (sleep and nightmare): a dark dream mist off the blade, dim violet-blue motes
			{ "curseofalduin\\reapers\\daedric.nif", 2, {
				{ 3, 0, 8.0f, 20.0f, 0.7f, 1.0f, 1.8f, 3.0f, 2.6f, 5.0f, 12.0f, 4.0f, 4.0f, 1.2f, 18.0f, 0.6f, 1.8f, { 0.4f, 0.35f, 0.85f }, { 0.1f, 0.08f, 0.3f } },
				{ 0, 0, 5.0f, 14.0f, 0.7f, 0.6f, 1.2f, 1.5f, 0.4f, 6.0f, 14.0f, 6.0f, 8.0f, 1.6f, 30.0f, 0.9f, 2.6f, { 0.7f, 0.7f, 1.0f }, { 0.25f, 0.2f, 0.7f } } } },
			// the Arcane Maul (magic): arcane blue motes and mist off its crystal head
			{ "curseofalduin\\priests\\morokei_maul.nif", 2, {
				{ 0, 0, 7.0f, 20.0f, 0.4f, 0.6f, 1.2f, 1.5f, 0.4f, 6.0f, 14.0f, 6.0f, 8.0f, 1.6f, 30.0f, 0.9f, 2.6f, { 0.75f, 0.88f, 1.0f }, { 0.2f, 0.4f, 1.0f } },
				{ 3, 0, 8.0f, 20.0f, 0.4f, 1.0f, 1.8f, 2.4f, 2.4f, 5.0f, 12.0f, 4.0f, 4.0f, 1.2f, 18.0f, 0.6f, 1.8f, { 0.45f, 0.6f, 1.0f }, { 0.12f, 0.18f, 0.5f } } } },
		};
		constexpr int kKinds = 6;   // 0 spark, 1 flame, 2 smoke, 3 mist, 4 shard, 5 glint
		constexpr const char* kPools[kKinds] = { "CurseOfAlduin\\fx\\pe_ember.nif", "CurseOfAlduin\\fx\\pe_flame.nif", "CurseOfAlduin\\fx\\pe_smoke.nif", "CurseOfAlduin\\fx\\pe_mist.nif",
			"CurseOfAlduin\\fx\\pe_shard.nif", "CurseOfAlduin\\fx\\pe_glint.nif" };
		constexpr int kPoolN[kKinds] = { 160, 128, 20, 40, 48, 4 };   // (Dec 15: Alduin's breath and its slash need many more flames and embers)
		struct Part { RE::NiPoint3 at, v; float age = 0, life = 0, size = 0, seed = 0; const Style* st = nullptr; bool on = false; };
		struct Pool
		{
			RE::NiPointer<RE::NiAVObject> obj;
			std::vector<RE::NiAVObject*>  node;
			std::vector<RE::BSGeometry*>  geo;
			std::vector<RE::BSEffectShaderMaterial*> mat;
			std::vector<Part>             p;
		};
		Pool g_pool[kKinds];
		struct Emitters { RE::NiAVObject* host = nullptr; std::vector<RE::NiAVObject*> edge, hot; float owed[4]{}; };
		Emitters g_em[2];   // [hand]
		std::uint32_t g_rng = 0x1214u;
		float Rand() { g_rng ^= g_rng << 13, g_rng ^= g_rng >> 17, g_rng ^= g_rng << 5; return (g_rng & 0xFFFFFF) / float(0x1000000); }
		float Rand(float a, float b) { return a + (b - a) * Rand(); }

		bool PoolReady(int k, RE::NiNode* a_scene)
		{
			auto& P = g_pool[k];
			if (!P.obj) {
				P.obj = Gun::LoadModel(kPools[k]);
				if (!P.obj) { logger::warn("weaponfx: the particles {} could not be loaded", kPools[k]); return false; }
				const int n = kPoolN[k];
				P.node.assign(n, nullptr), P.geo.assign(n, nullptr), P.mat.assign(n, nullptr), P.p.assign(n, Part{});
				for (int i = 0; i < n; ++i) {
					P.node[i] = P.obj->GetObjectByName(fmt::format("p{:02d}_bb", i).c_str());
					auto* sh = P.obj->GetObjectByName(fmt::format("p{:02d}", i).c_str());
					P.geo[i] = sh ? sh->AsGeometry() : nullptr;
					if (P.geo[i]) {
						auto* ep = netimmerse_cast<RE::BSEffectShaderProperty*>(P.geo[i]->GetGeometryRuntimeData().shaderProperty.get());
						P.mat[i] = ep ? static_cast<RE::BSEffectShaderMaterial*>(ep->material) : nullptr;
						P.geo[i]->SetAppCulled(true);
					}
				}
				logger::info("weaponfx: blade particles {} ready", kPools[k]);
			}
			if (P.obj->parent != a_scene) {
				if (P.obj->parent) P.obj->parent->DetachChild2(P.obj.get());
				a_scene->AttachChild(P.obj.get(), true);
			}
			const auto& pw = a_scene->world;   // (the pool's root where the world is: its cards' places are then world places)
			const RE::NiMatrix3 inv = pw.rotate.Transpose();
			P.obj->local.rotate = inv;
			P.obj->local.translate = (inv * (RE::NiPoint3{} - pw.translate)) / std::max(0.0001f, pw.scale);
			P.obj->local.scale = 1.0f / std::max(0.0001f, pw.scale);
			return true;
		}
		void Birth(const Style& S, const Emitters& E, int a_view)
		{
			auto& P = g_pool[S.kind];
			int slot = -1;
			float oldest = -1.0f;
			for (int i = 0; i < static_cast<int>(P.p.size()); ++i) {
				if (!P.p[i].on) { slot = i; break; }
				const float f = P.p[i].age / std::max(0.01f, P.p[i].life);
				if (f > oldest) oldest = f, slot = i;
			}
			if (slot < 0) return;
			const bool edge = !E.edge.empty() && (E.hot.empty() || Rand() < S.edgeShare);
			const auto& from = edge ? E.edge : E.hot;
			auto* o = from[static_cast<std::size_t>(Rand() * from.size()) % from.size()];
			RE::NiPoint3 w = o->world.translate;
			if (a_view == 1) w = Gun::ViewmodelToWorld(w);
			Part& q = P.p[slot];
			q.at = w + RE::NiPoint3{ Rand(-0.6f, 0.6f), Rand(-0.6f, 0.6f), Rand(-0.6f, 0.6f) };
			const float a = Rand(0.0f, 6.2832f), sd = Rand(0.0f, S.side);
			q.v = { std::cos(a) * sd, std::sin(a) * sd, Rand(S.up0, S.up1) };
			q.age = 0, q.life = Rand(S.life0, S.life1), q.size = S.size0 * Rand(0.7f, 1.3f), q.seed = Rand(0.0f, 100.0f), q.st = &S, q.on = true;
		}
		// one born at a place with its own first speed (a burst's shards, a flight's wake)
		void BirthAt(const Style& S, const RE::NiPoint3& a_at, const RE::NiPoint3& a_v)
		{
			auto& st = RE::BSShaderManager::State::GetSingleton();
			RE::NiNode* scene = st.shadowSceneNode[0];
			if (!scene || !PoolReady(S.kind, scene)) return;
			auto& P = g_pool[S.kind];
			int slot = -1;
			float oldest = -1.0f;
			for (int i = 0; i < static_cast<int>(P.p.size()); ++i) {
				if (!P.p[i].on) { slot = i; break; }
				const float f = P.p[i].age / std::max(0.01f, P.p[i].life);
				if (f > oldest) oldest = f, slot = i;
			}
			if (slot < 0) return;
			Part& q = P.p[slot];
			q.at = a_at, q.v = a_v;
			q.age = 0, q.life = Rand(S.life0, S.life1), q.size = S.size0 * Rand(0.7f, 1.3f), q.seed = Rand(0.0f, 100.0f), q.st = &S, q.on = true;
		}
		// (Noah, Dec 14, 23:03: "remake the spectral javelin impact effect because currently it's kind of blurry and it needs to look cooler
		// as a wonder weapon" - his pick "Spectral shatter", and "Yes, spectral trail") its burst and its wake, in the same particles:
		//   kind, minTier, idle, fight, edge, life0, life1, size0, size1, up0, up1, side, lift, drag, wander, alpha, bright, c0, c1
		constexpr Style kShard{ 4, 0, 0, 0, 0, 0.45f, 0.8f, 6.0f, 0.4f, 0, 0, 0, -700.0f, 2.2f, 0, 1.0f, 2.2f, { 0.9f, 0.98f, 1.0f }, { 0.3f, 0.6f, 1.0f } };
		constexpr Style kSpark{ 0, 0, 0, 0, 0, 0.35f, 0.7f, 1.6f, 0.4f, 0, 0, 0, -500.0f, 2.8f, 0, 1.0f, 2.6f, { 1.0f, 1.0f, 1.0f }, { 0.35f, 0.65f, 1.0f } };
		constexpr Style kWisp{ 3, 0, 0, 0, 0, 0.9f, 1.5f, 10.0f, 2.6f, 0, 0, 0, 30.0f, 1.4f, 20.0f, 0.32f, 1.0f, { 0.6f, 0.85f, 1.0f }, { 0.2f, 0.35f, 0.6f } };
		constexpr Style kGlint{ 5, 0, 0, 0, 0, 0.14f, 0.16f, 70.0f, 1.0f, 0, 0, 0, 0, 0, 0, 1.0f, 3.0f, { 0.85f, 0.95f, 1.0f }, { 0.4f, 0.7f, 1.0f } };
		// (Dec 15, Alduin's Bane - World-Eater) the breath: tongues of Skyrim's fire poured out and swelling, embers flung with them; the
		// slash: a running crescent of flame and embers shed behind it
		constexpr Style kBreathFlame{ 1, 0, 0, 0, 0, 0.32f, 0.55f, 9.0f, 0.55f, 0, 0, 0, 60.0f, 1.6f, 40.0f, 0.85f, 1.4f, { 1, 1, 1 }, { 1, 1, 1 } };
		constexpr Style kBreathEmber{ 0, 0, 0, 0, 0, 0.5f, 1.0f, 1.8f, 0.4f, 0, 0, 0, 120.0f, 1.8f, 80.0f, 1.0f, 2.6f, { 1.0f, 0.9f, 0.5f }, { 0.6f, 0.08f, 0.02f } };
		constexpr Style kSlashFlame{ 1, 0, 0, 0, 0, 0.18f, 0.3f, 5.0f, 0.55f, 0, 0, 0, 80.0f, 3.0f, 30.0f, 0.85f, 1.4f, { 1, 1, 1 }, { 1, 1, 1 } };
		constexpr Style kSlashEmber{ 0, 0, 0, 0, 0, 0.35f, 0.7f, 1.6f, 0.4f, 0, 0, 0, 60.0f, 2.4f, 60.0f, 1.0f, 2.6f, { 1.0f, 0.92f, 0.55f }, { 0.7f, 0.12f, 0.03f } };
		float g_breathOwed[2]{}, g_slashOwed[2]{};
		struct Ring { RE::NiPointer<RE::NiAVObject> obj; RE::BSEffectShaderMaterial* mat = nullptr; RE::NiPoint3 at; float t = 9, radius = 0; };
		Ring g_ring[3];

		// (Noah, Dec 15, his pick "Library + real spells": the cards below never drew in game) the weapon's look is now real Skyrim particle
		// systems inside its own model (tools/fxlib.py: PSYS_t<tier>_<i|f>_<kind>), run by the game itself and seen by every co-op player;
		// here each is only shown or hidden - from its tier on, and the "f" (fight) ones only in a fight
		// (Noah, Dec 15, 20:12: "the effects neeed to fade in and out smooth too") a weapon's systems are never cut on and off: each eases
		// its light in over 0.5 s when its tier and the fight call for it, and out over 0.8 s, hidden only once it is dark
		std::unordered_map<RE::NiAVObject*, std::pair<float, float>> g_psysFade;   // node -> (fade 0..1, its shader's own brightness)
		std::unordered_set<RE::NiAVObject*> g_wild;   // (Dec 16) particle systems whose bound went wild: kept hidden
		void PsysFadeTo(RE::NiAVObject* a_n, bool a_show, float a_dt)
		{
			if (g_wild.contains(a_n)) { if (!a_n->GetAppCulled()) a_n->SetAppCulled(true); return; }
			auto* geo = a_n->AsGeometry();
			auto* ep = geo ? netimmerse_cast<RE::BSEffectShaderProperty*>(geo->GetGeometryRuntimeData().shaderProperty.get()) : nullptr;
			auto* m = ep ? static_cast<RE::BSEffectShaderMaterial*>(ep->material) : nullptr;
			if (!m) { if (a_n->GetAppCulled() == a_show) a_n->SetAppCulled(!a_show); return; }
			auto [it, fresh] = g_psysFade.try_emplace(a_n, std::pair<float, float>{ a_show ? 1.0f : 0.0f, m->baseColorScale });
			float& f = it->second.first;
			f = std::clamp(f + (a_show ? a_dt / 0.5f : -a_dt / 0.8f), 0.0f, 1.0f);
			const float e = f * f * (3.0f - 2.0f * f);
			m->baseColorScale = it->second.second * e;
			const bool cull = f <= 0.0f;
			if (a_n->GetAppCulled() != cull) a_n->SetAppCulled(cull);
		}
		// (Dec 16, his test: "the base version should have no flaming skull eyes or rune glow. That should be tier 1, and then tier 2 would
		// be the wisps that rotate around the next layer of the animation, and then tier 3 would be the full animation" - his pick: every
		// class weapon the same four steps) a class weapon's parts at its tier: Base nothing lit; Tier I its glow (the glow map's eyes,
		// runes and cracks, and its _glow / _flow / _pulse shells); Tier II + its Tier II effect and particles; Legendary its full look.
		// -1: not a tier part. (The Spellsword's Rapier keeps its element's colour from Tier I.)
		int ClassPart(std::string_view n, int a_tier, bool a_fight, bool a_casting)
		{
			constexpr auto npos = std::string_view::npos;
			if (n.starts_with("PSYS_t") && n.size() >= 9) {
				// (Dec 18, the Rapier's "Element in the cracks": a system named ..._el<n>... shows only with that touch in the other hand)
				const auto pe = n.find("_el");
				if (pe != npos && pe + 3 < n.size() && n[pe + 3] >= '0' && n[pe + 3] <= '9' && n[pe + 3] - '0' != -1) return 0;
				return a_tier >= std::max(n[6] - '0', 2) && (n[8] != 'f' || a_fight) ? 1 : 0;
			}
			const bool cast = n.find("_cast") != npos;
			const auto et = n.find("_et");
			if (et != npos && et + 3 < n.size() && n[et + 3] >= '1' && n[et + 3] <= '3') {
				const int t = n[et + 3] - '0';
				const auto el = n.find("_el");
				if (el != npos && el + 3 < n.size() && n[el + 3] >= '0' && n[el + 3] <= '9') {
					const int want = n[el + 3] - '0', has = -1;
					return t == a_tier && want != 9 && has == want && (!cast || a_casting) ? 1 : 0;   // (Dec 17, his pick: no spell in the other hand - plain steel, no look)
				}
				return t == a_tier && t >= 2 && (!cast || a_casting) ? 1 : 0;
			}
			if (cast) return a_casting && a_tier >= 2 ? 1 : 0;
			if (n.find("_glow") != npos || n.find("_flow") != npos || n.find("_pulse") != npos)
				return a_tier >= 1 ? 1 : 0;
			return -1;
		}
		// its glow map's light (the eyes, runes and cracks painted to glow) put out below Tier I, and given back from it
		std::unordered_map<RE::BSLightingShaderProperty*, RE::NiColor> g_dark;
		void GlowGate(RE::NiAVObject* a_root, bool a_on)
		{
			if (!a_root || (a_on && g_dark.empty())) return;
			if (g_dark.size() > 4096) g_dark.clear();   // (the inventory's models come and go: never let it grow)
			RE::BSVisit::TraverseScenegraphGeometries(a_root, [&](RE::BSGeometry* g) {
				auto* lp = netimmerse_cast<RE::BSLightingShaderProperty*>(g->GetGeometryRuntimeData().shaderProperty.get());
				if (!lp || !lp->emissiveColor) return RE::BSVisit::BSVisitControl::kContinue;
				auto& c = *lp->emissiveColor;
				const auto it = g_dark.find(lp);
				if (!a_on) {
					if (it == g_dark.end()) g_dark.emplace(lp, c);
					c.red = c.green = c.blue = 0.0f;
				} else if (it != g_dark.end()) {
					if (c.red == 0.0f && c.green == 0.0f && c.blue == 0.0f) c = it->second;
					g_dark.erase(it);
				}
				return RE::BSVisit::BSVisitControl::kContinue;
			});
		}
		// the same, at once (no easing), on a model not in the hand: the inventory's turning model, the weapon at your hip or back
		void TierStatic(RE::NiAVObject* a_root, int a_tier)
		{
			if (!a_root || a_tier < 0) return;
			RE::BSVisit::TraverseScenegraphObjects(a_root, [&](RE::NiAVObject* o) {
				const int r = ClassPart(o->name.c_str() ? o->name.c_str() : "", a_tier, false, false);
				if (r >= 0 && o->GetAppCulled() != (r == 0)) o->SetAppCulled(r == 0);
				return RE::BSVisit::BSVisitControl::kContinue;
			});
			GlowGate(a_root, a_tier >= 1);
		}
		// (Dec 20, his test: the sickle's blade invisible in first person and at the hip, and his body gone invisible - the log: the body's
		// bound 23,750 units, its centre halfway to the world's origin) our particle systems in world space (psysgraft `world`: trails left
		// where they were born) start each life with their bound at the world's origin, which pulls the weapon's and the whole body's
		// bound out there - the game then culls the blade and fades the body as if far away. On anything of ours on you (in a hand, at
		// the hip or back, a coat's look) they are kept in the weapon's own space: they follow the blade, and the bound stays on it.
		float g_localGrace = 0.0f;   // (Dec 20: a system just moved into its weapon's space keeps its old world bound a frame or two - the wild check waits)
		void LocalizePsys(RE::NiAVObject* a_root)
		{
			if (!a_root) return;
			static int told = 0;
			// (the old pooled cards' emitter points, EME_/EMC_ - empty nodes whose bound sits at the world's origin: off every model of ours)
			{
				std::vector<std::pair<RE::NiNode*, RE::NiAVObject*>> drop;
				RE::BSVisit::TraverseScenegraphObjects(a_root, [&](RE::NiAVObject* o) {
					const std::string_view nm = o->name.c_str() ? o->name.c_str() : "";
					if ((nm.starts_with("EME_") || nm.starts_with("EMC_")) && o->parent) drop.push_back({ o->parent, o });
					return RE::BSVisit::BSVisitControl::kContinue;
				});
				for (auto& [par, o] : drop) par->DetachChild2(o);
				if (!drop.empty()) g_localGrace = 0.6f;
				if (!drop.empty() && told++ < 8) logger::info("weaponfx: {} old emitter points taken off (their bound sat at the world's origin)", drop.size());
			}
			RE::BSVisit::TraverseScenegraphGeometries(a_root, [&](RE::BSGeometry* g) {
				auto* ps = netimmerse_cast<RE::NiParticleSystem*>(g);
				if (!ps || !ps->isWorldspace) return RE::BSVisit::BSVisitControl::kContinue;
				bool ours = false;
				for (auto* n = g->parent; n && !ours; n = n->parent) {
					const std::string_view nm = n->name.c_str() ? n->name.c_str() : "";
					ours = nm.starts_with("PSYS_") || nm == "CoatLook";
				}
				if (!ours) return RE::BSVisit::BSVisitControl::kContinue;
				ps->isWorldspace = false;
				ps->resetSystem = true;
				g_localGrace = 0.6f;
				if (told++ < 8) logger::info("weaponfx: {} kept in its weapon's space (a world-space system pulls the body's bound to the origin)", g->name.c_str());
				return RE::BSVisit::BSVisitControl::kContinue;
			});
		}
		// (Dec 21, his game: the hand node's first child is not always the weapon's own root - the systems of a held weapon were never
		// found among the host's children) every PSYS_ node anywhere under the hand's node, not descending into them
		std::vector<RE::NiAVObject*> HandPsys(RE::NiAVObject* a_root, bool a_left)
		{
			std::vector<RE::NiAVObject*> out;
			auto* wn = a_root ? a_root->GetObjectByName(a_left ? "SHIELD" : "WEAPON") : nullptr;
			std::function<void(RE::NiAVObject*)> walk = [&](RE::NiAVObject* o) {
				if (!o) return;
				if (std::string_view(o->name.c_str() ? o->name.c_str() : "").starts_with("PSYS_")) { out.push_back(o); return; }
				if (auto* n = o->AsNode()) for (auto& ch : n->GetChildren()) walk(ch.get());
			};
			walk(wn);
			return out;
		}
		// (Noah, Dec 21, 19:35, his pick for the Bonelord's Greatblade's swing: "Soul wisps thrown off") while the blade cuts, small bursts of soul
		// wisps (tools/necrolook.py wisps) are left where it passes, each flung the way the blade is going at that moment
		void SoulWisps(RE::PlayerCharacter* p, RE::NiNode* a_host, int a_view, float a_dt)
		{
			static RE::NiPoint3 last[2];
			static int lastView = -1, n = 0;
			static float gap = 0.0f;
			auto at = [&](float a_y) { const RE::NiPoint3 w = a_host->world * RE::NiPoint3{ 0, a_y, 0 }; return a_view == 1 ? Gun::ViewmodelToWorld(w) : w; };
			const RE::NiPoint3 tip = at(82.0f), mid = at(48.0f);
			const auto as = p->AsActorState()->GetAttackState();
			const bool cut = as == RE::ATTACK_STATE_ENUM::kSwing || as == RE::ATTACK_STATE_ENUM::kHit;
			if (!cut) n = 0;
			gap -= a_dt;
			if (cut && lastView == a_view && a_dt > 0.0005f && gap <= 0.0f && n < 6) {
				RE::NiPoint3 v = tip - last[0];
				const float speed = v.Length() / a_dt;
				if (speed > 220.0f && speed < 20000.0f) {   // (moving through the cut, never the wind-up or a jump of the camera)
					v.Unitize();
					v.z += 0.15f;
					v.Unitize();
					const float k = 0.15f + 0.85f * static_cast<float>((n * 3) % 5) / 4.0f;   // (up and down the blade, never all off its tip)
					const RE::NiPoint3 from = mid + (tip - mid) * k;
					// (its +Y the blade's way, rolled a different way each time) the wisps stretch off the blade over half a second and thin out
					RE::NiPoint3 x = std::abs(v.z) < 0.95f ? v.Cross(RE::NiPoint3{ 0, 0, 1 }) : RE::NiPoint3{ 1, 0, 0 };
					x.Unitize();
					const RE::NiPoint3 z = x.Cross(v);
					const float a = Rand(0.0f, 6.2832f), c = std::cos(a), s = std::sin(a);
					const RE::NiPoint3 X = x * c + z * s, Z = z * c - x * s;
					RE::NiMatrix3 m;
					m.entry[0][0] = X.x, m.entry[0][1] = v.x, m.entry[0][2] = Z.x;
					m.entry[1][0] = X.y, m.entry[1][1] = v.y, m.entry[1][2] = Z.y;
					m.entry[2][0] = X.z, m.entry[2][1] = v.z, m.entry[2][2] = Z.z;
					static const std::string kWisp[3] = { "CurseOfAlduin\\fx\\soul_wisp0.nif", "CurseOfAlduin\\fx\\soul_wisp1.nif", "CurseOfAlduin\\fx\\soul_wisp2.nif" };
					Gun::GrowTurned(kWisp[n % 3], from, m, 1.0f, 0.5f, 1.0f, 0.3f);
					if (n % 2 == 0) Gun::PsysFxAt("CurseOfAlduin\\fx\\soul_wisps.nif", from, 1.0f, 0.0f, 1.4f, v);   // (their fine motes)
					gap = 0.05f, ++n;
				}
			}
			last[0] = tip, last[1] = mid, lastView = a_view;
		}
		// (Noah, Dec 21, 21:28: the Carian Wand "needs casting visuals too in sync with the projectiles shot and the wand sound effects") the
		// cast's light, run by the cast itself: the star-charts down the shaft light from the hand up over the arm's own 0.31 s, fine stars drawn
		// in to the crystal; on the frame a shot leaves (WandKick - its sounds play there too) the crystal's cracks and edges flare and its
		// eight-pointed star opens at the tip with a throw of sparks; the Legendary ray holds the flare, swelling and settling as its sound does
		void WandCastLight(RE::NiNode* a_host, const std::vector<RE::NiAVObject*>& a_psys, int a_view, int a_hand, float a_dt)
		{
			struct Light { float charge = 0, flare = 0, ray = 0, t = 0, spark = 0; int shots = -1; };
			static Light g[2][2];
			Light& l = g[a_view == 1][a_hand];
			const bool held = Classes::WandCasting(), ready = Classes::WandCastReady(0.0f), ray = Classes::WandRayOn();
			// (Noah, Dec 23, 19:22: "the carian wand doesn't cast properly and doesn't shoot anything when holding down the attack") seen in his game: in first person the wand
			// pointed straight down your own line of sight, so everything it shot was seen from exactly behind - a dot. While it casts it leans out to the side, its tip well clear of
			// the crosshair, and what it shoots runs in across the view to where you aim
			if (a_view == 1 && a_host->parent) {
				static RE::NiAVObject* was[2]{};
				static RE::NiMatrix3   rest[2];
				static float           lean[2]{};
				static RE::NiPoint3    ys[2]{};
				const int h = a_hand ? 1 : 0;
				if (was[h] != a_host) was[h] = a_host, rest[h] = a_host->local.rotate, lean[h] = 0;
				lean[h] = std::clamp(lean[h] + (held ? a_dt / 0.22f : -a_dt / 0.30f), 0.0f, 1.0f);
				if (lean[h] > 0.001f) {
					const auto&  pw = a_host->parent->world;
					RE::NiPoint3 y = Gun::CrosshairPoint(3000.0f) - Gun::ViewmodelToWorld(pw.translate);
					if (y.Length() > 1.0f) {
						y.Unitize();
						RE::NiPoint3 right = y.Cross(RE::NiPoint3{ 0, 0, 1 });
						if (right.Length() < 1e-3f) right = { 1, 0, 0 };
						right.Unitize();
						y += right * (h ? -0.46f : 0.46f) + RE::NiPoint3{ 0, 0, 0.10f };
						y.Unitize();
						if (ys[h].Length() < 0.5f || lean[h] < 0.06f) ys[h] = y;
						ys[h] += (y - ys[h]) * std::clamp(a_dt * 14.0f, 0.0f, 1.0f);
						ys[h].Unitize();
						y = ys[h];
						RE::NiPoint3 x = y.Cross(RE::NiPoint3{ 0, 0, 1 });
						x.Unitize();
						const RE::NiPoint3 z = x.Cross(y);
						RE::NiMatrix3 to;
						to.entry[0][0] = x.x, to.entry[1][0] = x.y, to.entry[2][0] = x.z;
						to.entry[0][1] = y.x, to.entry[1][1] = y.y, to.entry[2][1] = y.z;
						to.entry[0][2] = z.x, to.entry[1][2] = z.y, to.entry[2][2] = z.z;
						const RE::NiMatrix3 local = pw.rotate.Transpose() * to;
						const float t = lean[h] * lean[h] * (3 - 2 * lean[h]);
						for (int r = 0; r < 3; ++r) for (int c = 0; c < 3; ++c) a_host->local.rotate.entry[r][c] = rest[h].entry[r][c] * (1 - t) + local.entry[r][c] * t;
					}
				} else a_host->local.rotate = rest[h];
			}
			l.t += a_dt;
			// (it fills as the arm comes out; while held it stays lit; let go, it sinks away over 0.45 s)
			l.charge = held ? std::min(1.0f, l.charge + a_dt / 0.31f) : std::max(0.0f, l.charge - a_dt / 0.45f);
			if (held && ready) l.charge = 1.0f;
			l.flare *= std::exp(-a_dt / 0.11f);
			l.ray = std::clamp(l.ray + (ray ? a_dt / 0.6f : -a_dt / 0.5f), 0.0f, 1.0f);   // (the beam's sounds: a 0.6 s swell in, half a second out)
			auto star = [&](float a_scale, float a_light) {
				const RE::NiPoint3 w = a_host->world * RE::NiPoint3{ 0, 39.7f, 0 };
				const RE::NiPoint3 at = a_view == 1 ? Gun::ViewmodelToWorld(w) : w;
				RE::NiPoint3 y = Gun::CrosshairPoint(4000.0f) - at;
				if (y.Length() < 1.0f) return;
				y.Unitize();
				RE::NiPoint3 x = std::abs(y.z) < 0.98f ? y.Cross(RE::NiPoint3{ 0, 0, 1 }) : RE::NiPoint3{ 1, 0, 0 };
				x.Unitize();
				const RE::NiPoint3 z = x.Cross(y);
				RE::NiMatrix3 m;
				m.entry[0][0] = x.x, m.entry[0][1] = y.x, m.entry[0][2] = z.x;
				m.entry[1][0] = x.y, m.entry[1][1] = y.y, m.entry[1][2] = z.y;
				m.entry[2][0] = x.z, m.entry[2][1] = y.z, m.entry[2][2] = z.z;
				if (a_light > 0) Gun::GrowTurned("CurseOfAlduin\\fx\\carian_flash.nif", at, m, a_scale, 0.16f, a_light, a_scale * 0.35f);
				Gun::PsysFxAt("CurseOfAlduin\\fx\\carian_sparks.nif", at, a_scale, 0.0f, 0.8f, y);
			};
			const int shots = Classes::WandShots();
			if (l.shots < 0) l.shots = shots;
			// (the view you're not in keeps count without drawing; with a wand in each hand the shot is the right hand's)
			if (shots != l.shots) l.shots = shots, l.flare = 1.0f, star(1.0f, 1.0f);
			if (ray && (l.spark -= a_dt) <= 0) l.spark = 0.3f, star(0.6f, 0.0f);   // (the ray: sparks off the tip as it pours)
			const float pour = l.ray * (0.72f + 0.16f * std::sin(l.t * 23.0f) + 0.12f * std::sin(l.t * 37.0f));
			const float flare = std::max(l.flare, pour);
			for (auto& ch : a_host->GetChildren()) {
				const std::string_view n = ch && ch->name.c_str() ? ch->name.c_str() : "";
				const bool ch6 = n.starts_with("Wand_charge"), fl = n.starts_with("Wand_flare");
				if (!ch6 && !fl) continue;
				float v = 0;
				if (ch6) {
					const float u = std::clamp(l.charge * 7.0f - static_cast<float>(n.back() - '0'), 0.0f, 1.0f);
					v = 1.5f * u * (l.charge < 1.0f || !held ? 1.0f : 0.55f) + 0.9f * l.flare;   // (its climbing front bright, then resting; every shot runs through it)
				} else {
					const float fill = std::clamp(l.charge * 1.8f - 0.8f, 0.0f, 1.0f);   // (the crystal last)
					v = n.ends_with("in") ? 0.55f * fill + 1.35f * flare : 0.25f * fill + 1.1f * flare;
				}
				if (ch->GetAppCulled() != (v < 0.01f)) ch->SetAppCulled(v < 0.01f);
				if (auto* geo = ch->AsGeometry()) {
					auto* ep = netimmerse_cast<RE::BSEffectShaderProperty*>(geo->GetGeometryRuntimeData().shaderProperty.get());
					if (auto* m = ep ? static_cast<RE::BSEffectShaderMaterial*>(ep->material) : nullptr) m->baseColorScale = v;
				}
			}
			for (auto* o : a_psys) if (std::string_view(o->name.c_str()).starts_with("PSYS_cast_in")) PsysFadeTo(o, held, a_dt);
		}
		void PsysGate(int a_view, float a_dt)
		{
			{
				// (Dec 20, his test: after a load the sickle's fresh copy was caught by the wild check below before this ran, and its
				// particles were taken off for good) every frame now - the weapon's subtree is small - and the check waits out the grace
				if (g_localGrace > 0) g_localGrace -= a_dt;
				if (auto* pl = RE::PlayerCharacter::GetSingleton(); pl) LocalizePsys(pl->Get3D(a_view == 1));
			}
			if (g_psysFade.size() > 512) g_psysFade.clear();   // (models come and go: never let it grow)
			auto* p = RE::PlayerCharacter::GetSingleton();
			if (!p || !p->Is3DLoaded()) return;
			const bool fight = p->IsInCombat();
			for (int hand = 0; hand < 2; ++hand) {
				auto* held = p->GetEquippedObject(hand == 1);
				if (!held || !held->IsWeapon()) continue;
				auto* host = Host(p->Get3D(a_view == 1), nullptr, hand == 1);
				if (!host) continue;
				// (Dec 21, the sickle's bubbles in his game: a placed copy of the model ran its particles, the one in the hand never did - a
				// held weapon's controllers are never started by the game) each new model in the hand has its controllers started once
				if (static std::unordered_set<RE::NiAVObject*> started; !started.contains(host)) {
					if (started.size() > 64) started.clear();
					started.insert(host);
					Gun::StartFromNow(host);
					if (static int told = 0; told++ < 12) logger::info("weaponfx: controllers started on {} ({} view)", held->GetName(), a_view == 1 ? "1st" : "3rd");
				}
				// (Dec 21, started and still still: nothing advances a held weapon's controllers - placed models are run by the game's own
				// list of animated objects, a weapon in the hand is not on it) its particle systems' controllers are run here, every frame
				{
					static float clock[2][2]{};
					clock[a_view == 1][hand] += a_dt;
					const float t = clock[a_view == 1][hand];
					const auto psysAll = HandPsys(p->Get3D(a_view == 1), hand == 1);
					// (Dec 23, 16:44, his game filmed: a blinding green clump round the fist and a green line from it to the sky after a change of view) a
					// system unseen for a while - the other view's copy, a tier's put away - lives all that time at once when it is seen again: its
					// particles all born together and flown off. It starts afresh instead
					struct Life { float last = -1.0f; std::chrono::steady_clock::time_point when; };
					static std::unordered_map<RE::NiParticleSystem*, Life> lives;
					const auto nowS = std::chrono::steady_clock::now();
					if (lives.size() > 800) lives.clear();
					for (auto* ch : psysAll) {
						RE::BSVisit::TraverseScenegraphGeometries(ch, [&](RE::BSGeometry* g) {
							if (auto* ps = netimmerse_cast<RE::NiParticleSystem*>(g)) {
								const float lu = ps->GetParticleSystemRuntimeData().lastUpdate;
								auto [it, fresh] = lives.try_emplace(ps, Life{ lu, nowS });
								if (!fresh && lu != it->second.last) it->second = { lu, nowS };
								else if (fresh || nowS - it->second.when > std::chrono::milliseconds(200)) ps->GetParticleSystemRuntimeData().resetSystem = true;   // (still since then: when it moves again it is from nothing)
							}
							return RE::BSVisit::BSVisitControl::kContinue;
						});
						// (Dec 21, the diagnostic: a held system's bound sat at radius 0 - the engine skips what it doesn't draw, so a system that
						// starts empty is never drawn and never run; the cloak, drawn always, ran) every held system drawn always, like the cloak
						(void)t;
						RE::BSVisit::TraverseScenegraphObjects(ch, [](RE::NiAVObject* x) {
							if (!x->GetFlags().all(RE::NiAVObject::Flag::kAlwaysDraw)) x->GetFlags().set(RE::NiAVObject::Flag::kAlwaysDraw);
							return RE::BSVisit::BSVisitControl::kContinue;
						});
					}
					// (Dec 21: a look at the held weapon's systems, a few times, while they still don't show in the hand)
					static float diagT[2]{ 2.0f, 2.0f }; static int diagC[2]{};
					float& diag = diagT[a_view == 1]; int& diagN = diagC[a_view == 1];
					if ((diag -= a_dt) <= 0 && diagN < 4) {
						diag = 4.0f; ++diagN;
						logger::info("weaponfx diag: {} PSYS nodes under the hand", psysAll.size());
						std::string chain; for (auto* q = host; q && chain.size() < 200; q = q->parent) chain += std::string(q->name.c_str() ? q->name.c_str() : "") + (q->GetAppCulled() ? "(c)" : "") + "<";
						logger::info("weaponfx diag: {} view {} host '{}' world {:.0f},{:.0f},{:.0f} chain {}", held->GetName(), a_view, host->name.c_str(), host->world.translate.x, host->world.translate.y, host->world.translate.z, chain);
						for (auto* ch : psysAll) {
							RE::BSVisit::TraverseScenegraphGeometries(ch, [&](RE::BSGeometry* g) {
								auto* ps = netimmerse_cast<RE::NiParticleSystem*>(g);
								if (!ps) return RE::BSVisit::BSVisitControl::kContinue;
								auto* ep = netimmerse_cast<RE::BSEffectShaderProperty*>(g->GetGeometryRuntimeData().shaderProperty.get());
								auto* m = ep ? static_cast<RE::BSEffectShaderMaterial*>(ep->material) : nullptr;
								auto& rd = ps->GetParticleSystemRuntimeData();
								int nc = 0; for (auto* c = g->GetControllers(); c; c = c->next.get()) ++nc;
								logger::info("weaponfx diag:   {} node culled {} geo culled {} bound r{:.0f} at {:.0f},{:.0f},{:.0f} world {} lastUpdate {:.2f} ctls {} scale {:.2f}",
									g->name.c_str(), ch->GetAppCulled(), g->GetAppCulled(), g->worldBound.radius, g->worldBound.center.x, g->worldBound.center.y, g->worldBound.center.z,
									rd.isWorldspace, rd.lastUpdate, nc, m ? m->baseColorScale : -1.0f);
								return RE::BSVisit::BSVisitControl::kContinue;
							});
						}
					}
				}
				// (Dec 16, his test: "its with any weapon from my mod even the wonders and stays until i unequip the weapon" - he turned
				// invisible in third person while swinging) a weapon's particle systems whose bound has gone wild (not a number, or
				// far past the weapon - particles strewn through the world) carry the whole body's bound with them, and the game
				// culls the body: such a system is hidden and logged
				if (a_view == 0 && g_localGrace <= 0) {
					std::vector<RE::NiPointer<RE::NiAVObject>> wild;
					for (auto& ch : host->GetChildren()) {
						if (!ch) continue;
						const auto& b = ch->worldBound;
						const bool bad = !std::isfinite(b.radius) || !std::isfinite(b.center.x) || !std::isfinite(b.center.y) || !std::isfinite(b.center.z) ||
						                 b.radius > 1500.0f || b.center.GetDistance(host->world.translate) > 1500.0f;
						if (bad && !g_wild.contains(ch.get())) {
							if (g_wild.size() > 256) g_wild.clear();
							g_wild.insert(ch.get());
							wild.push_back(ch);
							if (static int told = 0; told++ < 12) logger::warn("weaponfx: {} on {} - its bound gone wild (radius {}, {:.0f} from the hand): taken off", ch->name.c_str(), held->GetName(), b.radius, b.center.GetDistance(host->world.translate));
						}
					}
					for (auto& w : wild) host->DetachChild2(w.get());   // (taken off the model: its bound no longer the body's)
					if (auto* r3 = p->Get3D(false); r3) {
						const auto& b = r3->worldBound;
						if (static float said = 0; (!std::isfinite(b.radius) || b.radius > 5000.0f) && (said -= a_dt) <= 0) {
							said = 5.0f;
							logger::warn("weaponfx: your third-person body's bound is {} (centre {:.0f} {:.0f} {:.0f}) with {} in hand", b.radius, b.center.x, b.center.y, b.center.z, held->GetName());
						}
					}
				}
				if (hand == 0 && host->GetObjectByName("Soulcaller_cagesoul")) SoulWisps(p, host, a_view, a_dt);
				if (host->GetObjectByName("Wand_flare_in")) WandCastLight(host, HandPsys(p->Get3D(a_view == 1), hand == 1), a_view, hand, a_dt);
				int tier = Kit::TierOfWeapon(held);
				const bool cls = tier >= 0;   // (a class weapon: Dec 16's four steps)
				if (tier < 0) tier = 3;   // (wonders, the Tablet's and the priests' weapons: all of it)
								// (Dec 18: the Alchemist's blade poisons - "replaces its acid": while a coat is on the sickle its acid looks (the tier wraps and
				// particles) are put out; the coat's own look is hung on the blade by src/AlchSpells.inl TickCoatLook)
				bool sickle = false;
				for (auto& ch : host->GetChildren()) if (ch && std::string_view(ch->name.c_str()).starts_with("Sickle_")) { sickle = true; break; }
				// (Dec 21, 16:48, his words for the coats: "Should change the color of these effects. But keep the same visual effects.") the
				// sickle's own looks (tools/sicklelook.py: the runes' and cracks' glow, the Tier II mist and motes, the Legendary edge) stay on
				// under a coat, drawn in its colour instead of the acid's green
				const int coat = sickle ? Classes::SickleCoat() : -1;
				constexpr bool coated = false;
				// (Dec 21, ~20:35, his pick: "Yes, show the poison") the Base sickle is just the weapon, but while a poison is on it the runes and
				// cracks pulse in that poison's colour, as at Tier I
				if (sickle && coat >= 0 && tier < 1) tier = 1;
				if (sickle) {
					static const float kCoat[7][3] = { { 0.9f, 0.06f, 0.05f }, { 0.95f, 0.85f, 0.25f }, { 1.0f, 0.5f, 0.12f }, { 0.8f, 0.1f, 0.45f },
						{ 0.5f, 0.92f, 1.0f }, { 1.0f, 0.18f, 0.85f }, { 0.42f, 1.0f, 0.22f } };
					const float* to = kCoat[coat >= 0 && coat <= 5 ? coat : 6];
					// (Dec 21: the colour eases over as the coat runs up the blade)
					const float run = coat >= 0 ? Movement::CoatSweepDone() : -1.0f, k = run >= 0.0f ? run : 1.0f;
					const float c[3] = { kCoat[6][0] + (to[0] - kCoat[6][0]) * k, kCoat[6][1] + (to[1] - kCoat[6][1]) * k, kCoat[6][2] + (to[2] - kCoat[6][2]) * k };
					auto tint = [&](RE::NiAVObject* o) {
						RE::BSVisit::TraverseScenegraphGeometries(o, [&](RE::BSGeometry* g) {
							auto* ep = netimmerse_cast<RE::BSEffectShaderProperty*>(g->GetGeometryRuntimeData().shaderProperty.get());
							if (auto* m = ep ? static_cast<RE::BSEffectShaderMaterial*>(ep->material) : nullptr) m->baseColor.red = c[0], m->baseColor.green = c[1], m->baseColor.blue = c[2];
							return RE::BSVisit::BSVisitControl::kContinue;
						});
					};
					for (auto& ch : host->GetChildren()) if (ch && std::string_view(ch->name.c_str()).starts_with("Sickle_")) tint(ch.get());
					for (auto* ch : HandPsys(p->Get3D(a_view == 1), hand == 1)) tint(ch);
				}
				GlowGate(host, (!cls || tier >= 1) && !coated);
				for (auto* ch : HandPsys(p->Get3D(a_view == 1), hand == 1)) {
					const std::string_view n = ch->name.c_str();
					if (!n.starts_with("PSYS_t") || n.size() < 9) continue;
					const int need = cls ? std::max(n[6] - '0', 2) : n[6] - '0';
					const bool fightOnly = n[8] == 'f';
					bool show = tier >= need && (!fightOnly || fight) && !coated;
					const auto pe = n.find("_el");   // (the Rapier's element sets: only the touch in the other hand)
					if (pe != std::string_view::npos && pe + 3 < n.size() && n[pe + 3] >= '0' && n[pe + 3] <= '9') show = show && n[pe + 3] - '0' == -1;
					PsysFadeTo(ch, show, a_dt);
				}
				// (Noah, Dec 15, 20:57: "they should rise faster when swinging then slow down to its idle speed when not swinging") the effects
				// round a weapon (tools/outlineweapon.py exterior: shapes <model>_ext<n>, <model>_cast<n>) run their scroll faster through a
				// swing and ease back after; the cast ones (a wand's stars round its crystal) show only while it casts, eased in and out
				const auto as = p->AsActorState()->GetAttackState();
				const bool swing = as == RE::ATTACK_STATE_ENUM::kSwing || as == RE::ATTACK_STATE_ENUM::kHit || as == RE::ATTACK_STATE_ENUM::kFollowThrough || as == RE::ATTACK_STATE_ENUM::kDraw;
				static float speed[2]{ 1.0f, 1.0f };
				speed[hand] += ((swing ? 2.6f : 1.0f) - speed[hand]) * std::clamp(a_dt * (swing ? 8.0f : 2.0f), 0.0f, 1.0f);
				const bool casting = Classes::WandCasting();
				for (auto& ch : host->GetChildren()) {
					if (!ch) continue;
					const std::string_view n = ch->name.c_str();
					const bool cast = n.find("_cast") != std::string_view::npos;
					// (Dec 15, 23:03, his pick for the sickle "Grows each tier") <model>_et<n>: that tier's own effect round the blade, shown at
					// that tier only (a fainter one at Tier I, more at Tier II, the full one at Legendary - never stacked), eased in and out
					const auto et = n.find("_et");
					const bool tiered = et != std::string_view::npos && et + 3 < n.size() && n[et + 3] >= '1' && n[et + 3] <= '3';
					// (Dec 16: "the spellsword needs to have the color of whatever element is in the other hand if there is no spell in the other
					// hand it should be grey") <model>_et<n>_el<e>: the Rapier's look for the touch beside it (0 Flame .. 5 Gale, 9 none - silver)
					const auto el = n.find("_el");
					const bool elem = el != std::string_view::npos && el + 3 < n.size() && n[el + 3] >= '0' && n[el + 3] <= '9';
					int part = cls ? ClassPart(n, tier, fight, casting) : -1;
					if (coated && tiered && part > 0) part = 0;   // (the acid's wraps out under a coat)
					if (part >= 0 && !n.starts_with("PSYS_t")) {
						// (the glow shells breathe by their own controllers - shown or hidden whole, never faded over their breathing)
						if (!cast && !tiered) { if (ch->GetAppCulled() != (part == 0)) ch->SetAppCulled(part == 0); }
						else PsysFadeTo(ch.get(), part == 1, a_dt);
					}
					if (n.find("_ext") == std::string_view::npos && !cast && !tiered && !elem && n.find("_rar") == std::string_view::npos) continue;
					if (part < 0 && (cast || tiered || elem)) {   // (every gate at once - one fade, never two pulling against each other)
						bool show = true;
						if (cast) show = show && casting;
						if (tiered) show = show && tier == n[et + 3] - '0';
						if (elem) { const int want = n[el + 3] - '0', has = -1; show = show && want != 9 && has == want; }
						PsysFadeTo(ch.get(), show, a_dt);
					}
					for (auto* c = ch->GetControllers(); c; c = c->next.get()) c->frequency = speed[hand];
					if (auto* geo = ch->AsGeometry()) {
						if (auto* sp = geo->GetGeometryRuntimeData().shaderProperty.get())
							for (auto* c = sp->GetControllers(); c; c = c->next.get()) c->frequency = speed[hand];
					}
				}
			}
		}
		constexpr bool kCards = false;   // (the old pooled cards: off)
		void EmitTick(float a_dt, int a_view)
		{
			PsysGate(a_view, a_dt);
			if constexpr (!kCards) return;
			auto* p = RE::PlayerCharacter::GetSingleton();
			auto& st = RE::BSShaderManager::State::GetSingleton();
			RE::NiNode* scene = st.shadowSceneNode[0];
			if (!scene) return;
			const bool drawn = p && p->Is3DLoaded() && p->AsActorState()->IsWeaponDrawn();
			const bool fight = p && p->IsInCombat();
			const auto as = p ? p->AsActorState()->GetAttackState() : RE::ATTACK_STATE_ENUM::kNone;
			const bool swing = as == RE::ATTACK_STATE_ENUM::kSwing || as == RE::ATTACK_STATE_ENUM::kHit || as == RE::ATTACK_STATE_ENUM::kFollowThrough;
			bool any = false;
			for (int hand = 0; hand < 2; ++hand) {
				auto& E = g_em[hand];
				const Spec* spec = nullptr;
				RE::NiNode* host = nullptr;
				int tier = 3;
				if (drawn) {
					auto* held = p->GetEquippedObject(hand == 1);
					const std::string m = held && held->IsWeapon() ? ModelOf(held) : std::string{};
					for (const auto& s : kSpecs) if (m == s.model) spec = &s;
					if (spec) {
						host = Host(p->Get3D(a_view == 1), nullptr, hand == 1);
						if (const int t = Kit::TierOfWeapon(held); t >= 0) tier = t;
					}
				}
				if (host != E.host) {   // its emitters, found again whenever its model is a new one
					E.host = host, E.edge.clear(), E.hot.clear();
					if (host) {
						for (auto& ch : host->GetChildren()) {
							if (!ch) continue;
							const std::string_view n = ch->name.c_str();
							if (n.starts_with("EME_")) E.edge.push_back(ch.get());
							else if (n.starts_with("EMC_")) E.hot.push_back(ch.get());
						}
						logger::info("weaponfx: the {}-hand blade sheds particles from {} edge and {} glowing points", hand ? "left" : "right", E.edge.size(), E.hot.size());
					}
				}
				if (!spec || !host || (E.edge.empty() && E.hot.empty())) {
					for (auto& o : E.owed) o = 0;
					continue;
				}
				any = true;
				for (int i = 0; i < spec->n; ++i) {
					const Style& S = spec->s[i];
					if (tier < S.minTier || !PoolReady(S.kind, scene)) continue;
					E.owed[i] += (fight ? S.fight : S.idle) * (swing ? 1.6f : 1.0f) * a_dt;
					while (E.owed[i] >= 1.0f) E.owed[i] -= 1.0f, Birth(S, E, a_view);
				}
			}
			// each one on its own, wherever it was born
			for (int k = 0; k < kKinds; ++k) {
				auto& P = g_pool[k];
				if (!P.obj || !PoolReady(k, scene)) continue;
				bool live = false;
				for (int i = 0; i < static_cast<int>(P.p.size()); ++i) {
					Part& q = P.p[i];
					if (!q.on) continue;
					q.age += a_dt;
					if (q.age >= q.life || !q.st || !P.node[i] || !P.geo[i]) {
						q.on = false;
						if (P.geo[i]) P.geo[i]->SetAppCulled(true);
						continue;
					}
					live = true;
					const Style& S = *q.st;
					const float t = q.age / q.life;
					const float ph = q.seed + q.age * 3.1f;   // (turbulence: a slow sideways push turning with time, each its own)
					q.v.x += std::sin(ph) * S.wander * a_dt, q.v.y += std::cos(ph * 1.3f) * S.wander * a_dt;
					q.v.z += S.lift * a_dt;
					q.v *= std::exp(-S.drag * a_dt);
					q.at += q.v * a_dt;
					float sz, al;
					const float hot = 1.0f - t, mix = 1.0f - hot * hot;
					RE::NiColorA c{ S.c0[0] + (S.c1[0] - S.c0[0]) * mix, S.c0[1] + (S.c1[1] - S.c0[1]) * mix, S.c0[2] + (S.c1[2] - S.c0[2]) * mix, 1.0f };
					if (k == 5) {   // the crack of light: there and gone
						sz = q.size * (0.6f + 0.4f * t);
						al = S.alpha * (1.0f - t);
					} else if (k == 0 || k == 4) {   // a spark or a shard: cools from its first colour to its last and winks out, flickering
						sz = q.size * (1.0f - 0.6f * t);
						al = S.alpha * (t < 0.7f ? 1.0f : (1.0f - t) / 0.3f) * (0.75f + 0.25f * std::sin(q.seed * 7.0f + q.age * 40.0f));
					} else if (k == 1) {   // a tongue of fire: swells as it leaves the steel, then thins and goes
						sz = q.size * (t < 0.25f ? 0.6f + 1.6f * t : 1.0f - 0.45f * (t - 0.25f) / 0.75f);
						al = S.alpha * (t < 0.15f ? t / 0.15f : 1.0f - (t - 0.15f) / 0.85f);
					} else {   // smoke and mist: grow as they climb, thin from the start, gone at the end
						sz = q.size * (1.0f + (S.size1 - 1.0f) * t);
						al = S.alpha * (t < 0.2f ? t / 0.2f : 1.0f - (t - 0.2f) / 0.8f);
					}
					c.alpha = std::clamp(al, 0.0f, 1.0f);
					if (auto* m = P.mat[i]) {
						if (k == 1) m->baseColor.alpha = c.alpha;
						else m->baseColor = c;
						m->baseColorScale = S.bright;
					}
					P.node[i]->local.translate = q.at;
					P.node[i]->local.scale = std::max(0.01f, sz);
					P.geo[i]->SetAppCulled(false);
				}
				if (live || any) {
					RE::NiUpdateData ud;
					ud.time = 0.0f;
					P.obj->Update(ud);
				}
			}
			// the shock rings: racing out flat over the ground to the burst's edge, thinning as they go
			for (auto& R : g_ring) {
				if (!R.obj || R.t > 0.4f) continue;
				R.t += a_dt;
				const float k = std::min(1.0f, R.t / 0.32f), e = 1.0f - (1.0f - k) * (1.0f - k);
				if (R.obj->parent != scene) { if (R.obj->parent) R.obj->parent->DetachChild2(R.obj.get()); scene->AttachChild(R.obj.get(), true); }
				const auto& pw = scene->world;
				const RE::NiMatrix3 inv = pw.rotate.Transpose();
				R.obj->local.rotate = inv;
				R.obj->local.translate = (inv * (R.at - pw.translate)) / std::max(0.0001f, pw.scale);
				R.obj->local.scale = std::max(1.0f, R.radius * (0.1f + 0.9f * e)) / std::max(0.0001f, pw.scale);
				R.obj->SetAppCulled(R.t > 0.4f);
				if (R.mat) R.mat->baseColor.alpha = std::clamp(1.0f - k, 0.0f, 1.0f), R.mat->baseColorScale = 1.2f;
				RE::NiUpdateData ud;
				ud.time = 0.0f;
				R.obj->Update(ud);
			}
		}
	}

	// (Noah, Nov 29: the inventory's model - "if the weapon has animations it should show the animations"; his answer: its look
	// moving on it) the look an item wears, for the inventory's turning model: ours by the weapon, a class weapon's as you hold it
	std::string_view ItemArt(const RE::TESForm* a_w) { return ArtFor(a_w, false); }
	// (Dec 14, his pick "Spectral shatter") where the Spectral Javelin strikes: a sharp crack of pale-blue light, fine spectral shards
	// and sparks flung out (falling as they go), a thin shock ring racing over the ground to the burst's edge, ghost wisps rising after
	void Shatter(const RE::NiPoint3& a_at, float a_radius)
	{
		BirthAt(kGlint, a_at + RE::NiPoint3{ 0, 0, 30.0f }, {});
		const float sp = std::clamp(a_radius * 2.4f, 450.0f, 1100.0f);
		for (int i = 0; i < 36; ++i) {
			const float a = Rand(0.0f, 6.2832f), up = Rand(0.15f, 0.9f), s = sp * Rand(0.5f, 1.0f);
			BirthAt(kShard, a_at + RE::NiPoint3{ 0, 0, 25.0f }, { std::cos(a) * s * (1.0f - up * 0.5f), std::sin(a) * s * (1.0f - up * 0.5f), s * up });
		}
		for (int i = 0; i < 40; ++i) {
			const float a = Rand(0.0f, 6.2832f), up = Rand(0.1f, 1.0f), s = sp * Rand(0.7f, 1.3f);
			BirthAt(kSpark, a_at + RE::NiPoint3{ 0, 0, 25.0f }, { std::cos(a) * s, std::sin(a) * s, s * up });
		}
		for (int i = 0; i < 10; ++i) {
			const float a = Rand(0.0f, 6.2832f), r = Rand(0.0f, a_radius * 0.6f);
			BirthAt(kWisp, a_at + RE::NiPoint3{ std::cos(a) * r, std::sin(a) * r, 10.0f }, { 0, 0, Rand(30.0f, 70.0f) });
		}
		for (auto& R : g_ring) {
			if (R.t <= 0.4f) continue;
			if (!R.obj) {
				R.obj = Gun::LoadModel("CurseOfAlduin\\fx\\pe_ring.nif");
				if (!R.obj) break;
				RE::BSVisit::TraverseScenegraphGeometries(R.obj.get(), [&](RE::BSGeometry* g) {
					if (auto* ep = netimmerse_cast<RE::BSEffectShaderProperty*>(g->GetGeometryRuntimeData().shaderProperty.get())) R.mat = static_cast<RE::BSEffectShaderMaterial*>(ep->material);
					return RE::BSVisit::BSVisitControl::kContinue;
				});
			}
			R.at = a_at + RE::NiPoint3{ 0, 0, 6.0f }, R.radius = a_radius, R.t = 0;
			break;
		}
	}
	void FireBreath(const RE::NiPoint3& a_from, const RE::NiPoint3& a_dir, float a_dt)
	{
		RE::NiPoint3 d = a_dir;
		if (d.Length() < 1e-3f) return;
		d.Unitize();
		RE::NiPoint3 sx = d.Cross({ 0, 0, 1 });
		if (sx.Length() < 1e-3f) sx = { 1, 0, 0 };
		sx.Unitize();
		const RE::NiPoint3 sy = sx.Cross(d);
		auto cone = [&](float a_speed, float a_wide) {
			const float a = Rand(0.0f, 6.2832f), r = Rand(0.0f, a_wide);
			RE::NiPoint3 v = d + sx * (std::cos(a) * r) + sy * (std::sin(a) * r);
			v.Unitize();
			return v * a_speed * Rand(0.75f, 1.15f);
		};
		g_breathOwed[0] += 180.0f * a_dt, g_breathOwed[1] += 90.0f * a_dt;
		while (g_breathOwed[0] >= 1.0f) g_breathOwed[0] -= 1.0f, BirthAt(kBreathFlame, a_from + d * Rand(10.0f, 40.0f), cone(1100.0f, 0.45f));
		while (g_breathOwed[1] >= 1.0f) g_breathOwed[1] -= 1.0f, BirthAt(kBreathEmber, a_from + d * Rand(10.0f, 60.0f), cone(1300.0f, 0.55f));
	}
	void EmberSlash(const RE::NiPoint3& a_at, const RE::NiPoint3& a_dir, const RE::NiPoint3& a_right, float a_half, float a_dt)
	{
		g_slashOwed[0] += 260.0f * a_dt, g_slashOwed[1] += 160.0f * a_dt;
		auto onArc = [&]() {   // (a crescent across your swing: its ends trailing a little behind its middle)
			const float u = Rand(-1.0f, 1.0f);
			return a_at + a_right * (u * a_half) - a_dir * (u * u * a_half * 0.45f) + RE::NiPoint3{ 0, 0, Rand(-6.0f, 6.0f) };
		};
		while (g_slashOwed[0] >= 1.0f) g_slashOwed[0] -= 1.0f, BirthAt(kSlashFlame, onArc(), a_dir * 300.0f);
		while (g_slashOwed[1] >= 1.0f) g_slashOwed[1] -= 1.0f, BirthAt(kSlashEmber, onArc(), a_dir * 500.0f + RE::NiPoint3{ Rand(-60.0f, 60.0f), Rand(-60.0f, 60.0f), Rand(0.0f, 80.0f) });
	}
	// (Noah, Dec 21, 20:52: "come up with something that you think makes the most sense and looks the best") the Spectral Javelin's wake: every
	// 1.5 m it leaves its own pale ghost hanging where it passed, gone in a third of a second (fx/javelin_ghost.nif), and a scatter of the fine
	// cyan and gold stars it sheds (fx/javelin_wake.nif) - real systems of ours in place of the cards that never drew (tools/magelook.py)
	void Wake(const RE::NiPoint3& a_at, const RE::NiPoint3& a_v, float a_dt)
	{
		(void)a_dt;
		static RE::NiPoint3 last{};
		static int n = 0;
		const float gone = a_at.GetDistance(last);
		if (gone < 60.0f || a_v.Length() < 1.0f) return;
		last = a_at;
		if (gone > 1500.0f) { n = 0; return; }   // (a new throw: nothing left in your own hand)
		RE::NiPoint3 y = a_v;
		y.Unitize();
		RE::NiPoint3 x = std::abs(y.z) < 0.98f ? y.Cross(RE::NiPoint3{ 0, 0, 1 }) : RE::NiPoint3{ 1, 0, 0 };
		x.Unitize();
		const RE::NiPoint3 z = x.Cross(y);
		RE::NiMatrix3 m;
		m.entry[0][0] = x.x, m.entry[0][1] = y.x, m.entry[0][2] = z.x;
		m.entry[1][0] = x.y, m.entry[1][1] = y.y, m.entry[1][2] = z.y;
		m.entry[2][0] = x.z, m.entry[2][1] = y.z, m.entry[2][2] = z.z;
		const RE::NiPoint3 back = a_at - y * 60.0f;
		Gun::GrowTurned("CurseOfAlduin\\fx\\javelin_ghost.nif", back, m, 1.0f, 0.33f, 0.5f);
		if (n++ % 2 == 0) Gun::PsysFxAt("CurseOfAlduin\\fx\\javelin_wake.nif", back, 1.0f, 0.0f, 1.2f, y);
	}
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
	void ClassTierModel(RE::NiAVObject* a_root, const RE::TESForm* a_w)
	{
		if (a_root && a_w) TierStatic(a_root, Kit::TierOfWeapon(a_w));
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
		static auto last = std::chrono::steady_clock::now();
		const auto nowT = std::chrono::steady_clock::now();
		const float dt = std::clamp(std::chrono::duration<float>(nowT - last).count(), 0.0f, 0.1f);
		last = nowT;
		const auto* cam = RE::PlayerCamera::GetSingleton();
		const int view = cam && cam->IsInFirstPerson() ? 1 : 0;   // (the trail follows the blade you see)
		// (Dec 16, his test: "The Summoner's Scythe shows the tier 3 weapon animation when I first equip it, and then it goes away to the
		// base version when I draw it") a class weapon put away - at your hip or on your back - wears its tier too, four times a second
		if (static float every = 0; p && p->Is3DLoaded() && !ok && (every -= dt) <= 0) {
			every = 0.25f;
			for (const bool left : { false, true }) {
				auto* w = p->GetEquippedObject(left);
				const int t = w && w->IsWeapon() ? Kit::TierOfWeapon(w) : -1;
				if (t < 0) continue;
				const auto id = fmt::format("{:08X}", w->GetFormID()), idl = fmt::format("{:08x}", w->GetFormID());
				bool found = false;
				std::string seen;
				for (const bool fp : { false, true }) {
					if (!p->Get3D(fp)) continue;
					RE::BSVisit::TraverseScenegraphObjects(p->Get3D(fp), [&](RE::NiAVObject* o) {
						const std::string_view n = o->name.c_str() ? o->name.c_str() : "";
						if (!o->AsNode() || !n.starts_with("Weapon")) return RE::BSVisit::BSVisitControl::kContinue;
						if (n.find(id) == std::string_view::npos && n.find(idl) == std::string_view::npos) {
							if (seen.size() < 200) seen += std::string(n) + "; ";
							return RE::BSVisit::BSVisitControl::kContinue;
						}
						TierStatic(o, t), found = true;
						return RE::BSVisit::BSVisitControl::kContinue;
					});
				}
				if (static int told = 0; !found && told++ < 3) logger::info("weaponfx: {} put away - its model not found by name (seen: {})", w->GetName(), seen);
			}
		}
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
					const bool ramp = true;   // (Dec 4: one edge glint for every look - each tier brighter, as the wand's always was)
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
					// (Noah, Nov 27 test: "The mutagen staff effect is not properly on the staffs orb it's lower") the Flask Lock Pistol's
					// first-person model sits 14 units further up its own length than the one its look was fitted to (set lower in the
					// hand): its look moved up with it
					if (v == 1 && H.path.find("flaskweap_philosopher") != std::string::npos) H.obj->local.translate = { 0.0f, 14.0f, 0.0f };
					RE::NiUpdateData ud;
					H.obj->Update(ud);
				}
			}
			{
				const int lk = hand == 0 ? Classes::HandLookKey() : -1;
				const int t = lk >= 0 && held ? Kit::TierOfWeapon(held) : -1;
				auto& Hv = g_hung[hand][view];
				TrailTick(hand, held, ok && !art.empty() && Hv.obj && Hv.obj->parent ? Hv.obj.get() : nullptr, dt, t);
			}
		}
		EmitTick(dt, view);
	}
}
