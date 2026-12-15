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
				if (!ch || ch.get() == a_ours) continue;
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
			const char* pool;
			int         count;
			float       idle, fight;          // births a second
			float       edgeShare;            // the share born on the edges (the rest in the glowing cracks)
			float       life0, life1;         // seconds
			float       size0, size1;         // its size at birth (units), its size at the end (a multiple)
			float       up0, up1, side;       // first speed up, and sideways
			float       lift, drag, wander;   // buoyancy, slowing, turbulence
			float       alpha;                // peak opacity
			float       bright;               // light (embers: their heat)
			int         kind;                 // 0 ember, 1 flame, 2 smoke
		};
		struct Spec { const char* model; Style styles[3]; };
		// Alduin's Bane (Dec 14, his Picture 1: "the ember cracks, the smoke and embers") fire licking off its edges, embers spitting from
		// its cracks, eyes and gem, a thin ash smoke rising off it all
		constexpr Spec kSpecs[] = {
			{ "curseofalduin\\wonder\\bane.nif", {
				{ "CurseOfAlduin\\fx\\pe_ember.nif", 64, 16.0f, 42.0f, 0.35f, 0.6f, 1.4f, 0.9f, 0.4f, 25.0f, 60.0f, 14.0f, 45.0f, 1.4f, 70.0f, 1.0f, 2.2f, 0 },
				{ "CurseOfAlduin\\fx\\pe_flame.nif", 48, 12.0f, 38.0f, 0.7f, 0.22f, 0.45f, 2.6f, 0.55f, 45.0f, 75.0f, 8.0f, 30.0f, 3.0f, 25.0f, 0.85f, 1.3f, 1 },
				{ "CurseOfAlduin\\fx\\pe_smoke.nif", 20, 2.5f, 7.0f, 0.5f, 1.2f, 2.0f, 3.0f, 2.2f, 18.0f, 30.0f, 6.0f, 10.0f, 1.0f, 12.0f, 0.14f, 1.0f, 2 } } },
		};
		struct Part { RE::NiPoint3 at, v; float age = 0, life = 0, size = 0, seed = 0; bool on = false; };
		struct Pool
		{
			RE::NiPointer<RE::NiAVObject> obj;
			std::vector<RE::NiAVObject*>  node;
			std::vector<RE::BSGeometry*>  geo;
			std::vector<RE::BSEffectShaderMaterial*> mat;
			std::vector<Part>             p;
			float                         owed = 0;
		};
		Pool g_pool[3];
		RE::NiAVObject* g_emHost = nullptr;
		std::vector<RE::NiAVObject*> g_emEdge, g_emHot;
		std::uint32_t g_rng = 0x1214u;
		float Rand() { g_rng ^= g_rng << 13, g_rng ^= g_rng >> 17, g_rng ^= g_rng << 5; return (g_rng & 0xFFFFFF) / float(0x1000000); }
		float Rand(float a, float b) { return a + (b - a) * Rand(); }

		void PoolHide(Pool& P)
		{
			for (std::size_t i = 0; i < P.p.size(); ++i) {
				if (P.p[i].on && i < P.geo.size() && P.geo[i]) P.geo[i]->SetAppCulled(true);
				P.p[i].on = false;
			}
		}
		bool PoolReady(Pool& P, const Style& S, RE::NiNode* a_scene)
		{
			if (!P.obj) {
				P.obj = Gun::LoadModel(S.pool);
				if (!P.obj) { logger::warn("weaponfx: the particles {} could not be loaded", S.pool); return false; }
				P.node.assign(S.count, nullptr), P.geo.assign(S.count, nullptr), P.mat.assign(S.count, nullptr), P.p.assign(S.count, Part{});
				for (int i = 0; i < S.count; ++i) {
					P.node[i] = P.obj->GetObjectByName(fmt::format("p{:02d}_bb", i).c_str());
					auto* sh = P.obj->GetObjectByName(fmt::format("p{:02d}", i).c_str());
					P.geo[i] = sh ? sh->AsGeometry() : nullptr;
					if (P.geo[i]) {
						auto* ep = netimmerse_cast<RE::BSEffectShaderProperty*>(P.geo[i]->GetGeometryRuntimeData().shaderProperty.get());
						P.mat[i] = ep ? static_cast<RE::BSEffectShaderMaterial*>(ep->material) : nullptr;
						P.geo[i]->SetAppCulled(true);
					}
				}
				logger::info("weaponfx: blade particles {} ready", S.pool);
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

		void EmitTick(float a_dt, int a_view)
		{
			auto* p = RE::PlayerCharacter::GetSingleton();
			const Spec* spec = nullptr;
			RE::NiNode* host = nullptr;
			if (p && p->Is3DLoaded() && p->AsActorState()->IsWeaponDrawn()) {
				auto* held = p->GetEquippedObject(false);
				const std::string m = held && held->IsWeapon() ? ModelOf(held) : std::string{};
				for (const auto& s : kSpecs) if (m == s.model) spec = &s;
				if (spec) host = Host(p->Get3D(a_view == 1), nullptr, false);
			}
			auto& st = RE::BSShaderManager::State::GetSingleton();
			RE::NiNode* scene = st.shadowSceneNode[0];
			if (!scene) return;
			// its emitters (found again whenever its model is a new one)
			if (host != g_emHost) {
				g_emHost = host, g_emEdge.clear(), g_emHot.clear();
				if (host) {
					for (auto& ch : host->GetChildren()) {
						if (!ch) continue;
						const std::string_view n = ch->name.c_str();
						if (n.starts_with("EME_")) g_emEdge.push_back(ch.get());
						else if (n.starts_with("EMC_")) g_emHot.push_back(ch.get());
					}
					logger::info("weaponfx: the blade sheds particles from {} edge and {} glowing points", g_emEdge.size(), g_emHot.size());
				}
			}
			const bool emit = host && (!g_emEdge.empty() || !g_emHot.empty());
			const bool fight = p && p->IsInCombat();
			const auto as = p ? p->AsActorState()->GetAttackState() : RE::ATTACK_STATE_ENUM::kNone;
			const bool swing = as == RE::ATTACK_STATE_ENUM::kSwing || as == RE::ATTACK_STATE_ENUM::kHit || as == RE::ATTACK_STATE_ENUM::kFollowThrough;
			const auto where = [&](RE::NiAVObject* o) {
				RE::NiPoint3 w = o->world.translate;
				return a_view == 1 ? Gun::ViewmodelToWorld(w) : w;
			};
			for (int k = 0; k < 3; ++k) {
				auto& P = g_pool[k];
				if (!spec) {
					if (P.obj) PoolHide(P);
					continue;
				}
				const Style& S = spec->styles[k];
				if (!PoolReady(P, S, scene)) continue;
				// births
				if (emit) {
					P.owed += (fight ? S.fight : S.idle) * (swing ? 1.6f : 1.0f) * a_dt;
					while (P.owed >= 1.0f) {
						P.owed -= 1.0f;
						int slot = -1;
						float oldest = -1.0f;
						for (int i = 0; i < S.count; ++i) {
							if (!P.p[i].on) { slot = i; break; }
							const float f = P.p[i].age / std::max(0.01f, P.p[i].life);
							if (f > oldest) oldest = f, slot = i;
						}
						if (slot < 0) break;
						const bool edge = !g_emEdge.empty() && (g_emHot.empty() || Rand() < S.edgeShare);
						auto& from = edge ? g_emEdge : g_emHot;
						auto* o = from[static_cast<std::size_t>(Rand() * from.size()) % from.size()];
						Part& q = P.p[slot];
						q.at = where(o) + RE::NiPoint3{ Rand(-0.6f, 0.6f), Rand(-0.6f, 0.6f), Rand(-0.6f, 0.6f) };
						const float a = Rand(0.0f, 6.2832f), sd = Rand(0.0f, S.side);
						q.v = { std::cos(a) * sd, std::sin(a) * sd, Rand(S.up0, S.up1) };
						q.age = 0, q.life = Rand(S.life0, S.life1), q.size = S.size0 * Rand(0.7f, 1.3f), q.seed = Rand(0.0f, 100.0f), q.on = true;
					}
				} else {
					P.owed = 0;
				}
				// each one on its own
				for (int i = 0; i < S.count; ++i) {
					Part& q = P.p[i];
					if (!q.on) continue;
					q.age += a_dt;
					if (q.age >= q.life || !P.node[i] || !P.geo[i]) {
						q.on = false;
						if (P.geo[i]) P.geo[i]->SetAppCulled(true);
						continue;
					}
					const float t = q.age / q.life;
					// turbulence: a slow sideways push turning with time, each its own
					const float ph = q.seed + q.age * 3.1f;
					q.v.x += std::sin(ph) * S.wander * a_dt, q.v.y += std::cos(ph * 1.3f) * S.wander * a_dt;
					q.v.z += S.lift * a_dt;
					q.v *= std::exp(-S.drag * a_dt);
					q.at += q.v * a_dt;
					float sz, al;
					RE::NiColorA c{ 1, 1, 1, 1 };
					if (S.kind == 0) {   // an ember: a point that cools - white-yellow, orange, a dull red - and winks out, flickering
						sz = q.size * (1.0f - 0.6f * t);
						const float hot = 1.0f - t;
						c.red = 1.0f, c.green = 0.25f + 0.65f * hot * hot, c.blue = 0.05f + 0.45f * hot * hot * hot;
						al = S.alpha * (t < 0.7f ? 1.0f : (1.0f - t) / 0.3f) * (0.75f + 0.25f * std::sin(q.seed * 7.0f + q.age * 40.0f));
					} else if (S.kind == 1) {   // a tongue of fire: swells as it leaves the steel, then thins and goes
						sz = q.size * (t < 0.25f ? 0.6f + 1.6f * t : 1.0f - 0.45f * (t - 0.25f) / 0.75f);
						al = S.alpha * (t < 0.15f ? t / 0.15f : 1.0f - (t - 0.15f) / 0.85f);
					} else {   // smoke: grows as it climbs, thin from the start, gone at the end
						sz = q.size * (1.0f + (S.size1 - 1.0f) * t);
						al = S.alpha * (t < 0.2f ? t / 0.2f : 1.0f - (t - 0.2f) / 0.8f);
					}
					c.alpha = std::clamp(al, 0.0f, 1.0f);
					if (auto* m = P.mat[i]) {
						if (S.kind == 0) m->baseColor = c;
						else m->baseColor.alpha = c.alpha;
						m->baseColorScale = S.bright;
					}
					P.node[i]->local.translate = q.at;
					P.node[i]->local.scale = std::max(0.01f, sz);
					P.geo[i]->SetAppCulled(false);
				}
				RE::NiUpdateData ud;
				ud.time = 0.0f;
				P.obj->Update(ud);
			}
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
		static auto last = std::chrono::steady_clock::now();
		const auto nowT = std::chrono::steady_clock::now();
		const float dt = std::clamp(std::chrono::duration<float>(nowT - last).count(), 0.0f, 0.1f);
		last = nowT;
		const auto* cam = RE::PlayerCamera::GetSingleton();
		const int view = cam && cam->IsInFirstPerson() ? 1 : 0;   // (the trail follows the blade you see)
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
