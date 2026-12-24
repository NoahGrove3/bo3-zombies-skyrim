#include "CurseOfAlduin.h"
#include "CofferSpells.h"

// (Noah, 2026-11-26: "next I want to play in the actual game and test everything. So come up with a kit that I could use to test
// everything in all of the different tiers of weapons" - then: a power you cast, there only when turned on) the Tester's Kit: a lesser
// power that is yours while Data/SKSE/Plugins/CurseOfAlduin_Test.ini sits there (take the file away and the power goes with it - a
// player from the Nexus never has it).
// (Noah, Nov 30: "I want the test kit to automatically update and contain all of the items, weapons, & magic of the most current
// version of every build. The test kit should also have its own UI and can be opened from equipping the spell and using the shout
// button as it does now. It should also let me control spawning enemies, freeing echo alters, spawning the bosses and everything I
// need to have access to in order to efficiently test my mod") cast, it opens its own page over the paused game (src/HudTester.inl
// draws it; the Journal menu holds the game still under it). Its lists are read from the game as it is - every playable weapon,
// armour, potion, book and arrow in our plugin, every spell the Echo Altar gives (the other mods' too) and our own, every one of the
// dead and every boss in the generated tables, every city - so each build's newest things are in it without anyone adding them.
//   ITEMS        class kits at every tier, the wonders, relics and Tablet weapons; then every weapon, armour, potion, book of ours
//   MAGIC        every Echo Altar spell by class and ladder (learn or forget), our own spells and powers, the two shouts
//   THE NIGHT    the night now or as night N, the next night, dawn, the event nights, the mini-boss, the dead held back, the hour
//   THE DEAD     every one of the dead the nights raise, 1, 5 or 10 before you
//   BOSSES       each city's Dragon Priest, the night bosses, the mini-bosses
//   ECHO ALTARS  each city freed, its Dragon Priest next, back under the curse, or you there; a trial taken up here
//   YOU          god mode, endless magicka and stamina, Cursed Essence, your class, healed, the glider
//   BREWS        (Dec 2) every brew taken as bought - the altar's blessing - or given back
// (Dec 2) shown in the order a test goes: YOU, ITEMS, MAGIC, BREWS, ECHO ALTARS (a trial taken up or failed), THE NIGHT, THE DEAD, BOSSES
namespace coa::Tester
{
	namespace
	{
		constexpr const char* kFile = "Data/SKSE/Plugins/CurseOfAlduin_Test.ini";
		constexpr std::string_view kPlugin = "CurseOfAlduin.esp";
		bool  g_on = false;        // the file was there at the last look
		bool  g_endless = false;   // endless magicka and stamina
		bool  g_calm = false;      // the dead held back
		float g_look = 0;
		std::atomic<bool> g_ui{ false };
		std::chrono::steady_clock::time_point g_uiAsked{};
		std::mutex  g_statusLock;
		std::string g_status;

		void Said(std::string a_what)
		{
			logger::info("tester: {}", a_what);
			std::scoped_lock l(g_statusLock);
			g_status = std::move(a_what);
		}

		RE::SpellItem* Power()
		{
			auto* dh = RE::TESDataHandler::GetSingleton();
			return dh ? dh->LookupForm<RE::SpellItem>(gen::kTesterKitSpell, gen::kPlugin) : nullptr;
		}
		bool Ours(const RE::TESForm* a_f)
		{
			auto* file = a_f ? a_f->GetFile(0) : nullptr;
			if (!file) return false;
			std::string n(file->GetFilename());
			std::transform(n.begin(), n.end(), n.begin(), [](unsigned char c) { return static_cast<char>(std::tolower(c)); });
			return n == "curseofalduin.esp";
		}
		bool Loaded(std::string_view a_plugin)
		{
			auto* dh = RE::TESDataHandler::GetSingleton();
			return dh && (dh->LookupLoadedModByName(a_plugin) || dh->LookupLoadedLightModByName(a_plugin));
		}
		std::string NameOf(const RE::TESForm* a_f)
		{
			const char* n = a_f ? a_f->GetName() : nullptr;
			return n && *n ? std::string(n) : std::string();
		}
		void Give(RE::TESBoundObject* a_item, int a_n = 1)
		{
			auto* p = RE::PlayerCharacter::GetSingleton();
			if (p && a_item) p->AddObjectToContainer(a_item, nullptr, a_n, nullptr);
		}
		RE::NiPoint3 Ahead(float a_dist)
		{
			auto* p = RE::PlayerCharacter::GetSingleton();
			const float yaw = p->GetAngleZ();
			return p->GetPosition() + RE::NiPoint3{ std::sin(yaw) * a_dist, std::cos(yaw) * a_dist, 40.0f };
		}
		void God(bool a_on)
		{
			auto* p = RE::PlayerCharacter::GetSingleton();
			if (!p || a_on == RE::PlayerCharacter::IsGodMode()) return;
			if (auto* factory = RE::IFormFactory::GetConcreteFormFactoryByType<RE::Script>()) {
				if (auto* script = factory->Create()) {
					script->SetCommand("tgm");
					script->CompileAndRun(p);
					delete script;
				}
			}
		}

		// ---- what our plugin holds, read once from the game (the build's own records: its newest are here without a list)
		struct Item { RE::TESBoundObject* form; std::string name, kind; };
		std::array<std::vector<Item>, 4> g_items;   // weapons, armour, potions, books and more
		std::vector<RE::SpellItem*> g_ourSpells;
		bool g_built = false;
		const char* WeaponKind(RE::TESObjectWEAP* w)
		{
			switch (w->GetWeaponType()) {
			case RE::WEAPON_TYPE::kHandToHandMelee: return "Claws / fists";
			case RE::WEAPON_TYPE::kOneHandSword: return "Sword";
			case RE::WEAPON_TYPE::kOneHandDagger: return "Dagger";
			case RE::WEAPON_TYPE::kOneHandAxe: return "War axe";
			case RE::WEAPON_TYPE::kOneHandMace: return "Mace";
			case RE::WEAPON_TYPE::kTwoHandSword: return "Greatsword";
			case RE::WEAPON_TYPE::kTwoHandAxe: return "Battleaxe / warhammer";
			case RE::WEAPON_TYPE::kBow: return "Bow";
			case RE::WEAPON_TYPE::kStaff: return "Staff";
			case RE::WEAPON_TYPE::kCrossbow: return "Crossbow";
			default: return "Weapon";
			}
		}
		void Build()
		{
			if (g_built) return;
			auto* dh = RE::TESDataHandler::GetSingleton();
			if (!dh) return;
			g_built = true;
			std::unordered_set<RE::FormID> relics;
			for (const auto& b : gen::kCityBosses) if (auto id = dh->LookupFormID(b.weapon, gen::kPlugin)) relics.insert(id);
			std::unordered_set<std::string> seen;
			auto add = [&](int a_list, RE::TESBoundObject* f, std::string kind) {
				std::string n = NameOf(f);
				if (n.empty() || !seen.insert(std::to_string(a_list) + "|" + n + "|" + kind).second) return;   // (a tier's copies of one weapon: once)
				g_items[a_list].push_back({ f, std::move(n), std::move(kind) });
			};
			for (auto* w : dh->GetFormArray<RE::TESObjectWEAP>()) {
				if (!w || !Ours(w) || (w->formFlags & RE::TESObjectWEAP::RecordFlags::kNonPlayable) || w->weaponData.flags.any(RE::TESObjectWEAP::Data::Flag::kNonPlayable)) continue;
				std::string kind = WeaponKind(w);
				if (relics.contains(w->GetFormID())) kind += " - Dragon Priest relic";
				add(0, w, kind);
			}
			for (auto* a : dh->GetFormArray<RE::TESObjectARMO>()) {
				if (!a || !Ours(a) || (a->formFlags & RE::TESObjectARMO::RecordFlags::kNonPlayable)) continue;
				add(1, a, a->IsShield() ? "Shield" : a->IsHeavyArmor() ? "Heavy armour" : a->IsLightArmor() ? "Light armour" : "Clothing");
			}
			for (auto* a : dh->GetFormArray<RE::AlchemyItem>()) {
				if (a && Ours(a)) add(2, a, a->IsPoison() ? "Poison" : a->IsFood() ? "Food" : "Potion / flask");
			}
			for (auto* b : dh->GetFormArray<RE::TESObjectBOOK>()) {
				if (b && Ours(b)) add(3, b, b->TeachesSpell() ? "Spell tome" : "Book");
			}
			for (auto* m : dh->GetFormArray<RE::TESAmmo>()) {
				if (m && Ours(m) && !(m->formFlags & RE::TESAmmo::RecordFlags::kNonPlayable)) add(3, m, "Arrows / bolts");
			}
			for (auto* m : dh->GetFormArray<RE::TESObjectMISC>()) {
				if (m && Ours(m)) add(3, m, "Miscellaneous");
			}
			for (auto& l : g_items) std::sort(l.begin(), l.end(), [](const Item& a, const Item& b) { return a.kind != b.kind ? a.kind < b.kind : a.name < b.name; });
			std::unordered_set<RE::FormID> pool;
			for (const auto& s : coffer::kSpells) if (auto* sp = dh->LookupForm<RE::SpellItem>(s.id, s.plugin)) pool.insert(sp->GetFormID());
			auto* power = Power();
			for (auto* sp : dh->GetFormArray<RE::SpellItem>()) {
				if (!sp || !Ours(sp) || sp == power || pool.contains(sp->GetFormID()) || NameOf(sp).empty()) continue;
				const auto t = sp->GetSpellType();
				if (t != RE::MagicSystem::SpellType::kSpell && t != RE::MagicSystem::SpellType::kLesserPower && t != RE::MagicSystem::SpellType::kPower) continue;
				g_ourSpells.push_back(sp);
			}
			std::sort(g_ourSpells.begin(), g_ourSpells.end(), [](auto* a, auto* b) { return NameOf(a) < NameOf(b); });
			logger::info("tester: the kit reads {} weapons, {} armour, {} potions, {} books and more, {} spells of ours, {} of the altar's", g_items[0].size(), g_items[1].size(), g_items[2].size(), g_items[3].size(), g_ourSpells.size(), pool.size());
		}

		Row Head(std::string a_name) { Row r; r.name = std::move(a_name); r.head = true; return r; }

		// ---- ITEMS
		std::vector<Row> Items(int a_sub)
		{
			std::vector<Row> v;
			auto* dh = RE::TESDataHandler::GetSingleton();
			if (a_sub == 0) {
				// (Dec 16, the kit made current - his "update the whole test kit to the mod's current state": no Ascends, each class its
				// weapon, its six and its armour, by today's names)
				static const std::vector<std::string> kTiers{ "BASE", "I", "II", "LEGENDARY" };
				static constexpr const char* kPath[4] = { "Necromancer: scythe, the six undead", "Battle-mage: Carian Wand, the six spells",
					                                      "Alchemist: sickle, the six poisons", "Doomcaller: Word-Wall Blade, the six shouts" };
				for (int c = 0; c < 4; ++c) {
					Row r;
					r.name = std::string(kPath[c]) + " and armour";
					r.sub = "Becomes your class, its whole kit at that tier";
					r.state = Classes::Get() == c ? "YOURS" : "";
					r.acts = kTiers;
					r.run = [c](int t) {
						const int tier = std::clamp(t, 0, 3);
						if (Classes::Get() != c) Classes::Choose(c);
						Kit::DevGiveClass(c, tier);
						Said(fmt::format("{} at {}", coffer::kClassName[c], kTiers[t]));
					};
					v.push_back(std::move(r));
				}
				Row w;
				w.name = "The four wonders, the Dragon Slayer and Alduin's Bane", w.sub = "Bonelord's Greatblade, Spectral Javelin, Catalyst Wand, Dragon Slayer, Alduin's Bane", w.acts = { "GIVE" };
				w.run = [](int) {
					auto* dh = RE::TESDataHandler::GetSingleton();
					for (int c = 0; c < 4; ++c) Classes::DevGiveWonder(c);
					Echo::DevGiveBane();
					if (dh) Give(dh->LookupForm<RE::TESObjectWEAP>(gen::kSlayerWeap, gen::kPlugin));
					Said("the wonders, the Dragon Slayer and Alduin's Bane");
				};
				v.push_back(std::move(w));
				Row r;
				r.name = "The ten Dragon Priest relics", r.acts = { "GIVE" };
				r.run = [](int) {
					auto* dh = RE::TESDataHandler::GetSingleton();
					for (const auto& b : gen::kCityBosses) {
						auto* w = dh ? dh->LookupForm<RE::TESObjectWEAP>(b.weapon, gen::kPlugin) : nullptr;
						if (w && !w->IsBow() && !w->IsCrossbow()) Give(w);
					}
					Said("the ten Dragon Priest relics");
				};
				v.push_back(std::move(r));
				Row t;
				t.name = "Every Tablet weapon", t.sub = "At their full uses, never wearing", t.acts = { "GIVE" };
				t.run = [](int) { Tablet::DevKit(); Said("every Tablet weapon"); };
				v.push_back(std::move(t));
				return v;
			}
			Build();
			const int list = a_sub - 1;
			if (list < 0 || list >= static_cast<int>(g_items.size())) return v;
			const auto& items = g_items[list];
			Row all;
			all.name = fmt::format("All {} of these", items.size()), all.acts = { "GIVE ALL" };
			all.run = [list](int) {
				for (const auto& it : g_items[list]) Give(it.form, it.form->GetFormType() == RE::FormType::Ammo ? 50 : 1);
				Said(fmt::format("all {} given", g_items[list].size()));
			};
			v.push_back(std::move(all));
			auto* p = RE::PlayerCharacter::GetSingleton();
			std::string kind;
			for (const auto& it : items) {
				if (it.kind != kind) v.push_back(Head(kind = it.kind));
				Row r;
				r.name = it.name;
				const auto n = p ? p->GetItemCount(it.form) : 0;
				r.state = n > 0 ? fmt::format("x{}", n) : "";
				const bool stack = list >= 2;
				r.acts = stack ? std::vector<std::string>{ "GIVE 1", "GIVE 10" } : std::vector<std::string>{ "GIVE" };
				auto* f = it.form;
				const std::string name = it.name;
				r.run = [f, name, stack](int a) {
					const int n = stack && a == 1 ? 10 : f->GetFormType() == RE::FormType::Ammo ? 50 : 1;
					Give(f, n);
					Said(fmt::format("{} x{}", name, n));
				};
				v.push_back(std::move(r));
			}
			(void)dh;
			return v;
		}

		// ---- MAGIC
		std::vector<Row> Magic(int a_sub)
		{
			std::vector<Row> v;
			auto* dh = RE::TESDataHandler::GetSingleton();
			auto* p = RE::PlayerCharacter::GetSingleton();
			if (!dh || !p) return v;
			if (a_sub <= 3) {
				static constexpr int kCls[4] = { coffer::kSummoner, coffer::kDestruction, coffer::kAlchemist, coffer::kSpellsword };
				static constexpr const char* kPathName[4] = { "Necromancer", "Battle-mage", "Alchemist", "Doomcaller" };
				const int cls = kCls[a_sub];
				std::vector<RE::SpellItem*> mine;
				for (const auto& s : coffer::kSpells) if (s.cls == cls && Kit::LadderLive(cls, s.ladderLabel)) if (auto* sp = dh->LookupForm<RE::SpellItem>(s.id, s.plugin)) mine.push_back(sp);   // (Dec 16: the retired ladders left out)
				Row all;
				all.name = fmt::format("Every {} spell ({})", kPathName[a_sub], mine.size()), all.acts = { "LEARN ALL", "FORGET ALL" };
				all.run = [mine](int a) {
					auto* p = RE::PlayerCharacter::GetSingleton();
					for (auto* sp : mine) { if (a == 0) p->AddSpell(sp); else p->RemoveSpell(sp); }
					Said(a == 0 ? "every spell learned" : "every spell forgotten");
				};
				v.push_back(std::move(all));
				int ladder = -1;
				for (const auto& s : coffer::kSpells) {
					if (s.cls != cls || !Kit::LadderLive(cls, s.ladderLabel)) continue;
					if (s.ladder != ladder) ladder = s.ladder, v.push_back(Head(std::string(s.ladderLabel)));
					Row r;
					r.name = s.name;
					auto* sp = dh->LookupForm<RE::SpellItem>(s.id, s.plugin);
					r.sub = s.rungs > 1 ? fmt::format("Rung {} of {}{}", s.rung, s.rungs, s.rung == s.rungs ? ", Legendary" : "") : std::string("Base to Legendary as it is upgraded at the altar");
					if (!sp) { r.sub += "  (not installed)"; v.push_back(std::move(r)); continue; }
					r.state = p->HasSpell(sp) ? "KNOWN" : "";
					r.acts = { "LEARN", "FORGET" };
					const std::string name(s.name);
					r.run = [sp, name](int a) {
						auto* p = RE::PlayerCharacter::GetSingleton();
						if (a == 0) p->AddSpell(sp); else p->RemoveSpell(sp);
						Said(fmt::format("{} {}", name, a == 0 ? "learned" : "forgotten"));
					};
					v.push_back(std::move(r));
				}
				return v;
			}
			Build();
			v.push_back(Head("Shouts"));
			{
				Row r;
				r.name = "Tiny Terrors", r.sub = "Solitude's shout", r.acts = { "TEACH" };
				r.run = [](int) { Director::LearnDance(true); Said("Tiny Terrors taught"); };
				v.push_back(std::move(r));
				Row g;
				g.name = "Dragon's Updraft and the glider", g.sub = "Whiterun's shout; the glider unlocked on this computer", g.acts = { "TEACH" };
				g.run = [](int) { Movement::DevUnlockGlider(); Said("Dragon's Updraft and the glider"); };
				v.push_back(std::move(g));
			}
			v.push_back(Head("Our own spells and powers"));
			for (auto* sp : g_ourSpells) {
				Row r;
				r.name = NameOf(sp);
				const auto t = sp->GetSpellType();
				r.sub = t == RE::MagicSystem::SpellType::kSpell ? "Spell" : "Power";
				r.state = p->HasSpell(sp) ? "KNOWN" : "";
				r.acts = { "LEARN", "FORGET" };
				const std::string name = r.name;
				r.run = [sp, name](int a) {
					auto* p = RE::PlayerCharacter::GetSingleton();
					if (a == 0) p->AddSpell(sp); else p->RemoveSpell(sp);
					Said(fmt::format("{} {}", name, a == 0 ? "learned" : "forgotten"));
				};
				v.push_back(std::move(r));
			}
			return v;
		}

		// ---- THE NIGHT
		std::vector<Row> Night()
		{
			std::vector<Row> v;
			static const std::vector<std::string> kNights{ "1", "5", "10", "15", "20", "25", "30" };
			static constexpr int kN[7] = { 1, 5, 10, 15, 20, 25, 30 };
			const int next = Save::Get(gen::kAV_round) + 1;
			Row now;
			now.name = "The night falls now", now.sub = fmt::format("As the next night (night {})", next), now.state = Director::DevNightUp() ? "NIGHT" : "DAY", now.acts = { "NOW" };
			now.run = [](int) { Director::DevNight(0); Said("the night falls"); };
			v.push_back(std::move(now));
			Row as;
			as.name = "The night falls now, as night...", as.acts = kNights;
			as.run = [](int a) { Director::DevNight(kN[a]); Said(fmt::format("night {} falls", kN[a])); };
			v.push_back(std::move(as));
			Row nx;
			nx.name = "The next night to fall is night...", nx.sub = fmt::format("Now night {}", next), nx.acts = kNights;
			nx.run = [](int a) { Save::Set(gen::kAV_round, kN[a] - 1); Said(fmt::format("the next night is night {}", kN[a])); };
			v.push_back(std::move(nx));
			Row dawn;
			dawn.name = "Dawn now", dawn.sub = "The night ends", dawn.acts = { "DAWN" };
			dawn.run = [](int) { Director::DevDawn(); Said("dawn"); };
			v.push_back(std::move(dawn));
			Row calm;
			calm.name = "The dead held back", calm.sub = "None rise, and those up now are put away; the night goes on", calm.state = g_calm ? "ON" : "", calm.acts = { "ON", "OFF", "CLEAR THEM" };
			calm.run = [](int a) {
				if (a == 2) {
					Director::DevCalm(true);
					Tasks::Later(0.6f, [] { if (!g_calm) Director::DevCalm(false); });
					Said("the dead put away");
					return;
				}
				g_calm = a == 0;
				Director::DevCalm(g_calm);
				Said(g_calm ? "the dead held back" : "the dead rise again");
			};
			v.push_back(std::move(calm));
			v.push_back(Head("Event nights"));
			for (int t = 0; t < static_cast<int>(gen::kEvents.size()); ++t) {
				Row r;
				r.name = std::string(gen::kEvents[t].label), r.sub = std::string(gen::kEvents[t].banner), r.acts = { "NEXT WAVE", "TONIGHT" };
				r.run = [t](int a) { Director::DevTheme(t, a == 1); Said(fmt::format("{} {}", gen::kEvents[t].label, a == 1 ? "tonight" : "next wave")); };
				v.push_back(std::move(r));
			}
			Row mb;
			mb.name = "The night's mini-boss", mb.acts = { "NOW" };
			mb.run = [](int) { Director::DevMiniBoss(); Said("the mini-boss comes"); };
			v.push_back(std::move(mb));
			v.push_back(Head("The world"));
			Row hour;
			hour.name = "The hour", hour.acts = { "DAWN 6", "NOON 12", "DUSK 19", "MIDNIGHT 0" };
			hour.run = [](int a) {
				static constexpr float kH[4] = { 6, 12, 19, 0 };
				if (auto* cal = RE::Calendar::GetSingleton(); cal && cal->gameHour) cal->gameHour->value = kH[a];
				Said(fmt::format("the hour: {:.0f}:00", kH[a]));
			};
			v.push_back(std::move(hour));
			Row sky;
			sky.name = "The sky", sky.acts = { "BLOOD", "TWILIGHT", "AS IT IS" };
			sky.run = [](int a) { static constexpr const char* kS[3] = { "blood", "twilight", "off" }; Director::DevSky(kS[a]); Said(fmt::format("the sky: {}", kS[a])); };
			v.push_back(std::move(sky));
			return v;
		}

		// ---- THE DEAD and BOSSES (gen::kEnemies: every one the nights raise, as the sheet has them this build)
		bool IsBossRow(const gen::Enemy& e) { return e.bossEvery > 0; }
		bool IsMini(const gen::Enemy& e) { return e.elite || e.id.starts_with("mb_") || e.id.starts_with("mel_") || e.id.starts_with("eg_"); }
		Row EnemyRow(int i, std::vector<std::string> a_acts)
		{
			const auto& e = gen::kEnemies[i];
			Row r;
			r.name = std::string(e.label);
			r.sub = fmt::format("{}  -  from night {}{}", e.form.plugin, e.minRound, e.elite ? ", elite" : "");
			if (!Loaded(e.form.plugin)) { r.sub += "  (not installed)"; return r; }
			r.acts = std::move(a_acts);
			r.run = [i](int a) {
				static constexpr int kCount[3] = { 1, 5, 10 };
				const int n = kCount[std::clamp(a, 0, 2)];
				Director::DevSpawn(gen::kEnemies[i].id, n);
				Said(fmt::format("{} x{} before you", gen::kEnemies[i].label, n));
			};
			return r;
		}
		std::vector<Row> Dead(int a_sub)
		{
			std::vector<Row> v;
			Row mix;
			mix.name = "A wave's mix", mix.sub = "Zombies, as a night raises them", mix.acts = { "10", "30" };
			mix.run = [](int a) { Director::DevSpawn("zombie", a == 0 ? 10 : 30); Said(fmt::format("{} of the dead", a == 0 ? 10 : 30)); };
			if (a_sub == 0) v.push_back(std::move(mix));
			for (int i = 0; i < static_cast<int>(gen::kEnemies.size()); ++i) {
				const auto& e = gen::kEnemies[i];
				if (IsBossRow(e) || IsMini(e)) continue;
				const int sub = e.kind <= 0 ? 0 : e.kind == 1 ? 1 : e.kind == 2 ? 2 : 3;
				if (sub == a_sub) v.push_back(EnemyRow(i, { "1", "5", "10" }));
			}
			return v;
		}
		std::vector<Row> Bosses(int a_sub)
		{
			std::vector<Row> v;
			if (a_sub == 0) {
				for (int t = 0; t < static_cast<int>(gen::kCityBosses.size()); ++t) {
					const auto& b = gen::kCityBosses[t];
					Row r;
					r.name = std::string(b.name), r.sub = fmt::format("{}'s Dragon Priest  -  drops {}", gen::kTowns[t], b.weaponName), r.acts = { "RAISE HERE", "HIS RELIC" };
					r.run = [t](int a) {
						const auto& b = gen::kCityBosses[t];
						if (a == 1) {
							auto* dh = RE::TESDataHandler::GetSingleton();
							Give(dh ? dh->LookupForm<RE::TESObjectWEAP>(b.weapon, gen::kPlugin) : nullptr);
							Said(fmt::format("{}'s relic", b.name));
							return;
						}
						const bool ok = Director::RaiseChampion(t, b.row, b.name, b.health, Ahead(900.0f));
						Said(fmt::format("{} {}", b.name, ok ? "rises before you" : "could not rise"));
					};
					v.push_back(std::move(r));
				}
				return v;
			}
			for (int i = 0; i < static_cast<int>(gen::kEnemies.size()); ++i) {
				const auto& e = gen::kEnemies[i];
				if ((a_sub == 1 && IsBossRow(e)) || (a_sub == 2 && !IsBossRow(e) && IsMini(e))) {
					Row r = EnemyRow(i, { "RAISE" });
					if (IsBossRow(e)) r.sub += fmt::format(", every {} nights", e.bossEvery);
					v.push_back(std::move(r));
				}
			}
			if (a_sub == 2) {
				Row mb;
				mb.name = "Tonight's mini-boss", mb.sub = "As the night would choose it", mb.acts = { "RAISE" };
				mb.run = [](int) { Director::DevMiniBoss(); Said("the mini-boss comes"); };
				v.insert(v.begin(), std::move(mb));
			}
			return v;
		}

		// ---- ECHO ALTARS (a city's progress value: 1000000 + done*100000 + active*10000 + progress; 9000000 freed)
		std::vector<Row> Altars()
		{
			std::vector<Row> v;
			Row all;
			all.name = "Every city", all.acts = { "FREE ALL", "CURSE ALL" };
			all.run = [](int a) {
				for (int t = 0; t < static_cast<int>(gen::kTowns.size()); ++t) Curse::DevSet(t, a == 0 ? 9000000 : 1000000);
				Said(a == 0 ? "every city freed" : "every city back under the curse");
			};
			v.push_back(std::move(all));
			for (int t = 0; t < static_cast<int>(gen::kTowns.size()); ++t) {
				Row r;
				r.name = std::string(gen::kTowns[t]);
				const int steps = Curse::Steps(t);
				r.state = Curse::Freed(t) ? "FREED" : fmt::format("{} OF 3", std::min(steps, 3));
				r.sub = Curse::Freed(t) ? "Its Echo Altar is awake" : fmt::format("{} of its three trials done", std::min(steps, 3));
				r.acts = { "FREE", "PRIEST NEXT", "CURSE AGAIN", "GO THERE" };
				r.run = [t](int a) {
					if (a == 3) {
						auto* p = RE::PlayerCharacter::GetSingleton();
						for (const auto& l : gen::kLocations) {
							if (l.town != t) continue;
							if (auto* ref = RE::TESForm::LookupByID<RE::TESObjectREFR>(l.anchor); ref && p) { p->MoveTo(ref); Said(fmt::format("to {}", gen::kTowns[t])); }
							return;
						}
						Said(fmt::format("no way to {} found", gen::kTowns[t]));
						return;
					}
					static constexpr int kV[3] = { 9000000, 3760000, 1000000 };
					Curse::DevSet(t, kV[a]);
					Said(fmt::format("{}: {}", gen::kTowns[t], a == 0 ? "freed" : a == 1 ? "its Dragon Priest walks next" : "back under the curse"));
				};
				v.push_back(std::move(r));
			}
			v.push_back(Head("A trial, taken up now in the city you're in"));
			Row tr;
			tr.name = "The twelve trials (the pool)";
			for (int t = 0; t < Curse::TrialKinds(); ++t) tr.acts.push_back(Curse::TrialTitle(t));
			tr.run = [](int a) { Curse::DevTrial(a); Said(fmt::format("the trial: {}", Curse::TrialTitle(a))); };
			v.push_back(std::move(tr));
			Row fail;   // (Dec 2: trials can be failed)
			fail.name = "Fail the trial taken up here", fail.sub = "Its progress lost, the altar dark for 30 s, the Trial failed sound", fail.acts = { "FAIL IT" };
			fail.run = [](int) { Curse::DevFailTrial(); Said("the trial failed"); };
			v.push_back(std::move(fail));
			Row hide;
			hide.name = "The altars not yet freed sink again", hide.sub = "To rise when you find them", hide.acts = { "SINK THEM" };
			hide.run = [](int) { Shops::DevAltarHide(); Said("the altars sink"); };
			v.push_back(std::move(hide));
			return v;
		}

		// ---- BREWS (Dec 2) each one bought as at the altar - free - its blessing, its kick-in sound and its effect; or given back
		std::vector<Row> Brews()
		{
			std::vector<Row> v;
			Row all;
			all.name = "Every brew you hold", all.sub = "Given back, half their price back, as at the altar", all.acts = { "GIVE ALL BACK" };
			all.run = [](int) {
				for (int i = 0; i < static_cast<int>(gen::kPerks.size()); ++i) if (Save::PerkStacks(i) > 0) Perks::Refund(i);
				Said("every brew given back");
			};
			v.push_back(std::move(all));
			for (int i = 0; i < static_cast<int>(gen::kPerks.size()); ++i) {
				Row r;
				r.name = std::string(gen::kPerks[i].label);
				r.sub = gen::kPerkClass[i] >= 0 ? fmt::format("{}'s brew", coffer::kClassName[gen::kPerkClass[i]]) : std::string("Every class");
				r.state = Save::PerkStacks(i) > 0 ? "YOURS" : "";
				r.acts = { "BLESS", "GIVE BACK" };
				r.run = [i](int a) {
					if (a == 0) {
						if (Save::PerkStacks(i) > 0) Perks::Refund(i);   // (drunk again: given back first, so it plays)
						Perks::Grant(i);
						Said(fmt::format("blessed: {}", gen::kPerks[i].label));
					} else if (Save::PerkStacks(i) > 0) {
						Perks::Refund(i);
						Said(fmt::format("{} given back", gen::kPerks[i].label));
					}
				};
				v.push_back(std::move(r));
			}
			return v;
		}

		// ---- YOU
		std::vector<Row> You()
		{
			std::vector<Row> v;
			Row god;
			god.name = "God mode", god.state = RE::PlayerCharacter::IsGodMode() ? "ON" : "", god.acts = { "ON", "OFF" };
			god.run = [](int a) { God(a == 0); Said(a == 0 ? "god mode on" : "god mode off"); };
			v.push_back(std::move(god));
			Row end;
			end.name = "Endless magicka and stamina", end.state = g_endless ? "ON" : "", end.acts = { "ON", "OFF" };
			end.run = [](int a) { g_endless = a == 0; Said(g_endless ? "endless magicka and stamina" : "magicka and stamina as they are"); };
			v.push_back(std::move(end));
			Row pts;
			pts.name = "Cursed Essence", pts.sub = fmt::format("Now {}", Points::Get()), pts.acts = { "+1,000", "+10,000", "+50,000" };
			pts.run = [](int a) { static constexpr int kP[3] = { 1000, 10000, 50000 }; Points::Refund(kP[a]); Said(fmt::format("+{}", kP[a])); };
			v.push_back(std::move(pts));
			Row heal;
			heal.name = "Healed whole", heal.acts = { "HEAL" };
			heal.run = [](int) {
				auto* p = RE::PlayerCharacter::GetSingleton();
				auto* av = p->AsActorValueOwner();
				for (auto k : { RE::ActorValue::kHealth, RE::ActorValue::kMagicka, RE::ActorValue::kStamina }) {
					const float want = av->GetPermanentActorValue(k);
					if (const float now = av->GetActorValue(k); now < want) av->RestoreActorValue(k, want - now);
				}
				Said("healed");
			};
			v.push_back(std::move(heal));
			Row cls;
			cls.name = "Your class", cls.sub = Classes::Get() >= 0 ? std::string(Classes::Name(Classes::Get())) : std::string("None chosen"),
			cls.acts = { coffer::kClassName[0], coffer::kClassName[1], coffer::kClassName[2], coffer::kClassName[3] };
			cls.run = [](int a) { Classes::Choose(a); Said(fmt::format("you are the {}", coffer::kClassName[a])); };
			v.push_back(std::move(cls));
			return v;
		}
	}

	bool UiOpen() { return g_ui.load(); }
	void UiClose() { g_ui = false; }
	// (Noah, Dec 2: "make sure my test kit is correct and has everything that I need in the correct order with all of these new changes")
	// its pages in the order a test goes: set yourself up, take your gear and spells, drink brews, free altars and take up trials, then
	// the night, its dead and its bosses
	namespace
	{
		constexpr std::array<int, 8> kOrder{ 6, 0, 1, 7, 5, 2, 3, 4 };   // (each page's own number below: YOU, ITEMS, MAGIC, BREWS, ECHO ALTARS, THE NIGHT, THE DEAD, BOSSES)
		int Page(int a_shown) { return a_shown >= 0 && a_shown < static_cast<int>(kOrder.size()) ? kOrder[a_shown] : -1; }
	}
	std::vector<std::string> Sections() { return { "YOU", "ITEMS", "MAGIC", "BREWS", "ECHO ALTARS", "THE NIGHT", "THE DEAD", "BOSSES" }; }
	std::vector<std::string> Subs(int a_shown)
	{
		switch (Page(a_shown)) {
		case 0: return { "CLASS KITS", "WEAPONS", "ARMOUR", "POTIONS", "BOOKS & MORE" };
		case 1: return { "NECROMANCER", "BATTLE-MAGE", "ALCHEMIST", "DOOMCALLER", "OURS & SHOUTS" };
		case 3: return { "COMMON", "HEAVIES", "CASTERS & ARCHERS", "OTHERS" };
		case 4: return { "DRAGON PRIESTS", "NIGHT BOSSES", "MINI-BOSSES" };
		default: return {};
		}
	}
	std::vector<Row> Rows(int a_shown, int a_sub)
	{
		switch (Page(a_shown)) {
		case 0: return Items(a_sub);
		case 1: return Magic(a_sub);
		case 2: return Night();
		case 3: return Dead(a_sub);
		case 4: return Bosses(a_sub);
		case 5: return Altars();
		case 6: return You();
		case 7: return Brews();
		default: return {};
		}
	}
	std::string Status()
	{
		std::scoped_lock l(g_statusLock);
		return g_status;
	}
	std::string Toggles()
	{
		std::string s;
		if (RE::PlayerCharacter::IsGodMode()) s += "GOD MODE   ";
		if (g_endless) s += "ENDLESS   ";
		if (g_calm) s += "THE DEAD HELD BACK   ";
		s += Director::DevNightUp() ? fmt::format("NIGHT {}", Save::Get(gen::kAV_round)) : fmt::format("DAY - NEXT NIGHT {}", Save::Get(gen::kAV_round) + 1);
		return s;
	}

	void DevOpen()
	{
		if (auto* sp = Power()) {
			g_on = true;
			OnCast(sp->GetFormID());
		}
	}
	bool OnCast(RE::FormID a_spell)
	{
		auto* sp = Power();
		if (!sp || a_spell != sp->GetFormID()) return false;
		if (!g_on) return true;
		// (Noah, Nov 30: "its own UI ... opened from equipping the spell and using the shout button as it does now") the Journal menu
		// holds the game still; our page is drawn over it instead of the journal
		g_ui = true;
		g_uiAsked = std::chrono::steady_clock::now();
		Tasks::AddUI([] { if (auto* q = RE::UIMessageQueue::GetSingleton()) q->AddMessage(RE::JournalMenu::MENU_NAME, RE::UI_MESSAGE_TYPE::kShow, nullptr); });
		logger::info("tester: the kit's page opens");
		return true;
	}

	void Tick(float a_delta)
	{
		auto* p = RE::PlayerCharacter::GetSingleton();
		if (!p || !p->Is3DLoaded()) return;
		// (the page asked for, but the journal never came or has gone: not wanted any more)
		if (g_ui) {
			auto* ui = RE::UI::GetSingleton();
			if ((!ui || !ui->IsMenuOpen(RE::JournalMenu::MENU_NAME)) && std::chrono::steady_clock::now() - g_uiAsked > std::chrono::seconds(2)) g_ui = false;
		}
		if ((g_look -= a_delta) <= 0) {
			g_look = 2.0f;
			std::error_code ec;
			const bool on = std::filesystem::exists(kFile, ec);
			auto* sp = Power();
			if (sp) {
				const bool has = p->HasSpell(sp);
				if (on && !has) p->AddSpell(sp), logger::info("tester: the Tester's Kit is yours ({} is there)", kFile);
				else if (!on && has) p->RemoveSpell(sp), logger::info("tester: the Tester's Kit taken back (no {})", kFile);
			}
			if (on != g_on && !on) g_endless = false;
			g_on = on;
		}
		if (g_endless && g_on) {
			auto* av = p->AsActorValueOwner();
			for (auto v : { RE::ActorValue::kMagicka, RE::ActorValue::kStamina }) {
				const float want = av->GetPermanentActorValue(v);
				if (const float now = av->GetActorValue(v); now < want) av->RestoreActorValue(v, want - now);
			}
		}
	}
}
