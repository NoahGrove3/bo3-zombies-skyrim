#include "CurseOfAlduin.h"
#include "CofferSpells.h"
#include "WorkshopPicks.h"

// The four classes (Noah, the classes overhaul): Summoner, Destruction, Ranger, Spellsword. A new character picks one
// on a full-screen picker the moment it is out of the character creator; the pick hands over the class's starter kit.
// Any Echo Altar can switch class for 10,000 Cursed Essence. (Noah: "one inventory for each player so a player can mix
// and match") everything you carry - weapons, armour, spells - stays with you; a class's own powers (the horn, the
// Flask Lock Pistol, the flasks) answer only to that class. The class you take up gets its kit the first time.
// Co-save 'CLAS': [class+1] then, per class, [kit given][n] and n x [spell index, level].
namespace coa::Classes
{
	namespace
	{
		std::atomic<int>  g_class{ -1 };
		std::atomic<bool> g_open{ false };
		std::atomic<int>  g_sel{ 0 };
		std::atomic<bool> g_switching{ false };
		std::array<bool, 4>                                    g_kit{};
		std::array<std::vector<std::pair<int, int>>, 4>        g_stash;  // the spells a class you left carried (index, level)
		// (Noah: "switching classes - my items should stay in the correct class, almost like an inventory swap, saveable") each
		// class's gear waits in its own hidden chest (a persistent, disabled container) while another class is played
		std::array<RE::FormID, 4>                              g_chest{};      // per class: its chest's reference (0 none yet)
		struct OldSlot { int gun = -1, clip = 0, reserve = 0, level = 0; };  // (an older save's weapon slots: read and dropped)
		std::array<std::array<OldSlot, 3>, 4>                  g_slotStash{};  // per class: its three weapon slots (none now)
		std::array<std::vector<RE::FormID>, 4>                 g_wornStash;    // per class: what it had on / in hand
		std::array<std::vector<std::uint8_t>, 4>               g_perkStash;    // per class: its altar blessings' stacks
		std::array<std::vector<RE::FormID>, 4>                 g_extra;        // (the audit) per class: the altar's other spells it was taught (shells, support, pacts, wonders)
		std::uint8_t                                           g_guide = 0;    // (the guided first night) which of its cards have been shown (bits)
		std::chrono::steady_clock::time_point                  g_closedAt{};
		std::array<std::uint16_t, coffer::kLadders>            g_mastery{};  // kills made with each ladder's spell in hand (its summons' kills for the Summoner)
		// (src/ClassMoves.inl: each class's own Light, Heavy and Special - Noah's Nov 27 picks)
		void MovesHit(RE::Actor* a_target, RE::TESForm* a_src, bool a_power);
		void MovesKill(RE::Actor* a_dying, RE::TESForm* a_src);
		int  NecroSlots();   // (NecroSummons.inl)
		void NecroFell(RE::Actor* a_dying, bool a_bySummon);   // (Dec 23: a marked one that has just died keeps its soul for the ripping 3 s)
		void DoomKill(RE::TESForm* a_src);   // (src/DoomShouts.inl)
		void ShoutKill(RE::Actor* a_dying);
		void MovesSwing(int a_cls, bool a_power, RE::TESForm* a_w);
		void GreatbladeSwing(bool a_power);   // (Dec 13: the Bonelord's Greatblade's Shadow Cleave, ClassMoves.inl)
		void GlintBolt(RE::PlayerCharacter* a_p, RE::TESObjectWEAP* a_w);
		void WandSpell(RE::PlayerCharacter* a_p, RE::TESObjectWEAP* a_w);
		float WandEvery(RE::TESObjectWEAP* a_w);
		bool WandRays(RE::TESObjectWEAP* a_w);
		void RayTick(RE::PlayerCharacter* a_p, RE::TESObjectWEAP* a_w, float a_dt);
		bool RayPouring();
		void RayStop();
		void SetBeamCarrier(std::uint32_t a_mgef, std::uint32_t a_proj);   // (Dec 15: a held cast poured as a real beam - ClassMoves.inl)
		float AegisBlock(RE::Actor* a_by);
		void MovesTick(float a_dt);
		void MutagenStrike(RE::Actor* a_target, RE::TESForm* a_src, bool a_power);
		void ReaperSwing(bool a_power);   // (the Shadowflame Scythe's moves, ClassMoves.inl)

		RE::TESForm* Lookup(std::uint32_t a_id, std::string_view a_plugin)
		{
			auto* dh = RE::TESDataHandler::GetSingleton();
			return dh ? dh->LookupForm(a_id, a_plugin) : nullptr;
		}
		// a spell the altar teaches the class you play (not one of its ladders): learned, and kept with that class
		void Learn(RE::SpellItem* a_sp)
		{
			auto* p = RE::PlayerCharacter::GetSingleton();
			if (!p || !a_sp) return;
			p->AddSpell(a_sp);
			if (const int c = g_class.load(); c >= 0 && c < 4 && std::find(g_extra[c].begin(), g_extra[c].end(), a_sp->GetFormID()) == g_extra[c].end()) g_extra[c].push_back(a_sp->GetFormID());
		}
		// a bow or a crossbow (Noah: "remove the crossbows with the bows" - OffhandBows is no longer part of the game)
		bool IsRangerWeapon(const RE::TESObjectWEAP* a_w)
		{
			return a_w && (a_w->IsBow() || a_w->IsCrossbow());
		}
		int Rung1(int a_cls, std::string_view a_ladderLabel)
		{
			for (int i = 0; i < static_cast<int>(coffer::kSpells.size()); ++i) {
				const auto& s = coffer::kSpells[i];
				if (s.cls == a_cls && s.rung == 1 && a_ladderLabel == s.ladderLabel) return i;
			}
			return -1;
		}
	// (Noah: "the Dremora's voice lines kept repeating over and over just before the crash") every StartCombat is a new
	// combat bark: a summon is sent at a foe at most once in 2 s, and at the same foe again only after 8 s
	static bool SummonMayEngage(RE::Actor* a_s, RE::Actor* a_t)
	{
		struct Last { RE::FormID t = 0; std::chrono::steady_clock::time_point at{}; };
		static std::unordered_map<RE::FormID, Last> last;
		if (last.size() > 300) last.clear();
		const auto now = std::chrono::steady_clock::now();
		auto& l = last[a_s->GetFormID()];
		if (now - l.at < std::chrono::seconds(2)) return false;
		if (l.t == a_t->GetFormID() && now - l.at < std::chrono::seconds(8)) return false;
		l.t = a_t->GetFormID(), l.at = now;
		return true;
	}
		void GiveItem(RE::PlayerCharacter* a_p, RE::TESForm* a_form, int a_count, bool a_equip)
		{
			auto* obj = a_form ? a_form->As<RE::TESBoundObject>() : nullptr;
			if (!obj) return;
			if (a_count > 0) Forms::Give(a_p, obj, a_count);
			if (a_equip) {
				if (auto* em = RE::ActorEquipManager::GetSingleton()) em->EquipObject(a_p, obj, nullptr, 1, nullptr, false, false, false, true);
			}
		}
		// (Noah: "with a male character the class armour sets make my body invisible - they're for women") a piece fits
		// you when one of its addons has a model for your sex (the Drifter Outfit and the Wandering Summoner have none for men)
		bool Fits(const RE::TESObjectARMO* a_armo, bool a_female)
		{
			if (!a_armo) return true;
			// (a piece with no body model for either sex at all - the Light Orb, drawn by the plugin over your head - is
			// meant to be unseen on the body, and fits everyone)
			bool any = false;
			for (auto* aa : a_armo->armorAddons) {
				if (!aa) continue;
				const char* m = aa->bipedModels[a_female ? RE::SEXES::kFemale : RE::SEXES::kMale].GetModel();
				if (m && *m) return true;
				const char* o = aa->bipedModels[a_female ? RE::SEXES::kMale : RE::SEXES::kFemale].GetModel();
				any |= o && *o;
			}
			return !any;
		}
		bool PlayerFemale()
		{
			auto* p = RE::PlayerCharacter::GetSingleton();
			return p && p->GetActorBase() && p->GetActorBase()->IsFemale();
		}
		void GiveSpell(int a_index, bool a_left)
		{
			auto* p = RE::PlayerCharacter::GetSingleton();
			auto* sp = Arcana::Spell(a_index);
			if (!p || !sp) return;
			Arcana::Give(a_index, false);
			if (auto* em = RE::ActorEquipManager::GetSingleton()) {
				em->EquipSpell(p, sp, RE::TESForm::LookupByID<RE::BGSEquipSlot>(sp->GetSpellType() == RE::MagicSystem::SpellType::kLesserPower ? 0x25BEE : a_left ? 0x13F43 : 0x13F42));   // (Dec 22: a shout on the shout button)
			}
		}

		// (the Conjurer's Staff is gone: Corrosion took its work) Mysticism's Armoreater burst, drawn round a Corrosion bolt's hit
		// (Noah: "the Corrosion impact is way too big and I don't want it to shake my screen - it should be the size of the
		// area damage") its own bolts' bursts: Mysticism's (an area of 75 feet, a jolt on the camera) made quiet - no damage,
		// no shove, no screen effect - and each rung's area set to the burst our hit deals (3 m, a metre more each rung)
		// (Noah: "the one-handed weapons in the Echo Altar shouldn't have traditional enchantments - they contain one spell,
		// so it uses whatever spell is in your opposite hand") every one-handed Spellsword blade carries the mod's plain
		// "Contains 1 spell" enchantment (no fire, frost or fear of its own), its name without the " of ..." it no longer has
		void TuneSpellswordGear()
		{
			static bool done = false;
			if (done) return;
			auto* dh = RE::TESDataHandler::GetSingleton();
			auto* plain = dh ? dh->LookupForm<RE::EnchantmentItem>(0x003E16, "Spellsword.esp") : nullptr;
			if (!dh) return;
			done = true;
			if (!plain) {
				logger::info("classes: Spellsword.esp's plain spell-enchantment not found - its blades left as they are");
				return;
			}
			int n = 0;
			for (auto* w : dh->GetFormArray<RE::TESObjectWEAP>()) {
				if (!w || !w->GetFile(0) || w->GetFile(0)->GetFilename() != "Spellsword.esp") continue;
				if (!w->IsOneHandedSword() && !w->IsOneHandedDagger() && !w->IsOneHandedAxe() && !w->IsOneHandedMace()) continue;
				if (w->formEnchanting == plain) continue;
				w->formEnchanting = plain;
				std::string nm = w->GetName() ? w->GetName() : "";
				if (const auto at = nm.find(" of "); at != std::string::npos) nm.resize(at);
				for (std::string_view cut : { ", Advanced", " Empowered", " Modified" }) {
					if (const auto at = nm.find(cut); at != std::string::npos) nm.erase(at, cut.size());
				}
				for (std::string_view pre : { "Reverent ", "Dovah Sos " }) {
					if (nm.rfind(pre, 0) == 0) nm.erase(0, pre.size());
				}
				if (!nm.empty() && nm != w->GetName()) w->fullName = nm;
				++n;
			}
			logger::info("classes: {} one-handed Spellsword blades now hold one spell, no enchantment of their own", n);
		}
		void TuneCorrosion()
		{
			static bool done = false;
			if (done) return;
			done = true;
			for (int k = 0; k < static_cast<int>(coffer::kSpells.size()); ++k) {
				if (std::string_view(coffer::kSpells[k].ladderLabel) != "Reanimate" || coffer::kSpells[k].cls != coffer::kSummoner) continue;
				auto* sp = Arcana::Spell(k);
				if (!sp) continue;
				const float radius = 210.0f + 70.0f * static_cast<float>(coffer::kSpells[k].rung - 1);
				for (auto* e : sp->effects) {
					if (!e) continue;
					if (auto* m = e->baseEffect; m && m->data.explosion) {  // (Reanimate's bolts have no burst: left single-target)
						e->effectItem.area = static_cast<std::uint32_t>(radius / 21.33f + 0.5f);
						if (auto* q = Gun::Quiet(m->data.explosion)) {
							q->data.radius = std::min(q->data.radius, radius);
							m->data.explosion = q;
						}
					}
				}
				logger::info("classes: Corrosion rung {} ({}) - its burst {:.0f} units, quiet", coffer::kSpells[k].rung, sp->GetName(), radius);
			}
		}
		RE::BGSExplosion* StaffBurstLook()
		{
			static auto* m = RE::TESDataHandler::GetSingleton()->LookupForm<RE::EffectSetting>(0xAC7E88, "MysticismMagic.esp");
			return m ? m->data.explosion : nullptr;
		}
		// (Noah: "the belt lantern should be an equipable item like the book for battle mage classes") one Belt Lantern for
		// the character, worn: every class shares it (it never goes in a class's chest), so it is only handed over when you
		// have none and have never been given one
		bool g_lanternGiven = false;
		void GiveLantern(RE::PlayerCharacter* a_p)
		{
			auto* l = RE::TESDataHandler::GetSingleton()->LookupForm<RE::TESObjectARMO>(gen::kLanternItem, gen::kPlugin);
			if (!a_p || !l || g_lanternGiven) return;
			g_lanternGiven = true;
			if (a_p->GetItemCount(l) > 0) return;
			GiveItem(a_p, l, 1, true);
			logger::info("classes: the Dragonborn Cloak given, worn");
		}
		void GiveKit(int a_cls)
		{
			auto* p = RE::PlayerCharacter::GetSingleton();
			if (!p) return;
			const bool female = p->GetActorBase() && p->GetActorBase()->IsFemale();
			(void)female;
			// (Noah, 2026-11-21: "After a player selects a class it should go back to the echo alter UI under the kit section saying
			// Claim on each of the sets kits ... Players should have to claim their loot in the Echo Alter UI instead of it just
			// appearing in their inventory") nothing is handed over here: the starting kit (its weapon, its spells, its set) is the
			// class's own, waiting in the altar's Your Kit to be claimed (Kit::Select)
			GiveLantern(p);
			g_kit[a_cls] = true;
			Kit::OnKitGiven(a_cls);
			logger::info("classes: {} starter kit given", coffer::kClassName[a_cls]);
		}

		void Console(RE::TESObjectREFR* a_ref, const char* a_cmd)
		{
			if (auto* factory = RE::IFormFactory::GetConcreteFormFactoryByType<RE::Script>(); factory && a_ref) {
				if (auto* script = factory->Create()) {
					script->SetCommand(a_cmd);
					script->CompileAndRun(a_ref);
					delete script;
				}
			}
		}
		// (Noah: a new character holds only its race's powers and its class's kit) the vanilla starting spells and the spells
		// other mods slip into every character (their config menus and toggles) are taken off; run on the class pick and
		// every few seconds after, since some of those mods hand theirs back on each load
		void Purge()
		{
			auto* p = RE::PlayerCharacter::GetSingleton();
			if (!p) return;
			const int cls = g_class.load();
			auto unwanted = [cls](RE::SpellItem* a_sp) {
				if (!a_sp) return false;
				const auto type = a_sp->GetSpellType();
				if (type != RE::MagicSystem::SpellType::kSpell && type != RE::MagicSystem::SpellType::kLesserPower && type != RE::MagicSystem::SpellType::kPower) return false;
				std::string n = a_sp->GetName();
				for (auto& ch : n) ch = static_cast<char>(std::tolower(static_cast<unsigned char>(ch)));
				if (auto* f = a_sp->GetFile(0); f && std::string_view(f->GetFilename()) == "Skyrim.esm" && (n == "flames" || n == "healing" || n == "sparks")) return true;
				// (Noah: "a dragon's MCM item - I used it and it broke the game: spells stopped casting, some audio stopped")
				// Diverse Dragons' "ACCM: Diverse Dragons Col. 3 Spell Menu", whatever its full name says
				if (n.find("spell menu") != std::string::npos || n.rfind("accm", 0) == 0) return true;
				// (Noah: "remove the magical shout") the Wizard Warrior's shout slots go with its shout
				if (n.find("the wizard warrior") != std::string::npos && n.find("shout") != std::string::npos) return true;
				if (auto* f = a_sp->GetFile(0); f && std::string_view(f->GetFilename()) == "Skyrim.esm" && Arcana::IndexOf(a_sp) >= 0) return false;  // (an altar spell you were given)
				for (std::string_view bad : { "diverse dragons spell menu", "azurite meditation" }) {
					if (n.find(bad) != std::string::npos) return true;
				}
				// (Noah: "remove the import mode and magical shout for spellsword") the Wizard Warrior's Import Mode and Magical
				// Shouts go for every class (its Enchantment Powers stay the Spellsword's)
				(void)cls;
				return n.find("import mode") != std::string::npos || n.find("magical shout") != std::string::npos;
			};
			std::vector<RE::SpellItem*> drop;
			for (auto* sp : p->GetActorRuntimeData().addedSpells) {
				if (unwanted(sp)) drop.push_back(sp);
			}
			for (auto* sp : drop) {
				p->RemoveSpell(sp);
				logger::info("classes: {} taken off (not of your race or class)", sp->GetName());
			}
			// (Noah: "Obtain the Spellsword Manual - what is that for?") the Spellsword mod's own start quest: its manual
			// is never needed here (the Spellsword's kit comes from the class)
			if (auto* q = RE::TESDataHandler::GetSingleton()->LookupForm<RE::TESQuest>(0x009A24, "Spellsword.esp"); q && q->IsRunning()) {
				// (a console StopQuest didn't hold, nor Quest.Stop() through Papyrus, nor keeping it from starting with a new
				// game: the Spellsword mod's own scripts start it again) its objectives are put back to dormant every pass -
				// a quest showing none is not in the journal - and Stop tried natively a few times
				int hidden = 0;
				for (auto* o : q->objectives) {
					if (o && o->state.get() != RE::QUEST_OBJECTIVE_STATE::kDormant) {
						o->state = RE::QUEST_OBJECTIVE_STATE::kDormant;
						++hidden;
					}
				}
				q->data.flags.reset(RE::QuestFlag::kDisplayedInHUD, RE::QuestFlag::kActive);
				static int tries = 0;
				if (tries < 6) {
					++tries;
					q->Stop();
					Console(p, "StopQuest _Spellsword_Start_Quest");
				}
				if (hidden) logger::info("classes: the Spellsword mod's manual quest kept off the journal ({} objective(s) hidden, stop try {})", hidden, tries);
			}
			// (Noah: "Flames, Healing, Sparks - am I supposed to start with these?") the race's own starting spells go too
			// (its powers and abilities - Ancestor's Wrath - stay)
			if (auto* race = p->GetRace(); race && race->actorEffects) {
				std::vector<RE::SpellItem*> raceDrop;
				for (std::uint32_t i = 0; i < race->actorEffects->numSpells; ++i) {
					if (auto* sp = race->actorEffects->spells[i]; sp && sp->GetSpellType() == RE::MagicSystem::SpellType::kSpell && unwanted(sp)) raceDrop.push_back(sp);
				}
				for (auto* sp : raceDrop) {
					race->actorEffects->RemoveSpell(sp);
					p->RemoveSpell(sp);
					logger::info("classes: {} taken off the race's starting spells", sp->GetName());
				}
			}
			if (auto* base = p->GetActorBase(); base && base->actorEffects) {
				std::vector<RE::SpellItem*> baseDrop;
				for (std::uint32_t i = 0; i < base->actorEffects->numSpells; ++i) {
					if (unwanted(base->actorEffects->spells[i])) baseDrop.push_back(base->actorEffects->spells[i]);
				}
				for (auto* sp : baseDrop) {
					base->actorEffects->RemoveSpell(sp);
					p->RemoveSpell(sp);
					logger::info("classes: {} taken off the character's base spells", sp->GetName());
				}
			}
		}

		void DismissSummons();
		RE::FormID ResolveId(RE::FormID a_id)
		{
			RE::FormID n = 0;
			if (auto* si = SKSE::GetSerializationInterface(); si && si->ResolveFormID(a_id, n)) return n;
			return 0;
		}
		// (Noah: "each class its own loadout and inventory - weapons, magic, armour sets, all of it"; "potions, food and crafting
		// materials should be shared") a class's own: its weapons, ammunition, armour and clothing, scrolls and spell tomes.
		// Shared by every class: gold, potions, food, ingredients and crafting materials, keys, quest items, books and notes,
		// the night's relics (our plugin's own pieces, the Belt Lantern among them), and your underwear
		// (Noah: "I switched from Summoner to Spellsword and still kept all of my Summoner stuff") a class's things wait in its
		// own hidden chest; should the chest not be had, they are held in the co-save instead (the item and its count), so a
		// switch always takes them off you
		std::array<std::vector<std::pair<RE::FormID, std::int32_t>>, 4> g_held;
		std::array<std::vector<RE::FormID>, 4>                          g_spellStash;  // per class: its other spells (learned from tomes, other mods)
		RE::TESObjectREFR* ChestOf(int a_cls, bool a_make)
		{
			auto* p = RE::PlayerCharacter::GetSingleton();
			if (!p || a_cls < 0 || a_cls >= 4) return nullptr;
			auto* base = RE::TESDataHandler::GetSingleton()->LookupForm<RE::TESBoundObject>(gen::kClassChest, gen::kPlugin);
			if (g_chest[a_cls]) {
				if (auto* r = RE::TESForm::LookupByID<RE::TESObjectREFR>(g_chest[a_cls]); r && !r->IsDeleted() && base && r->GetBaseObject() == base) return r;  // (only our own chest - never a reused ID)
				logger::info("classes: {}'s chest {:08X} is gone", Name(a_cls), g_chest[a_cls]);
				g_chest[a_cls] = 0;
			}
			if (!a_make) return nullptr;
			if (!base) {
				logger::warn("classes: the class chest (COA_ClassChest) not found - {}'s things held in the save instead", Name(a_cls));
				return nullptr;
			}
			auto ref = p->PlaceObjectAtMe(base, true);
			if (!ref) {
				logger::warn("classes: {}'s chest could not be set down - its things held in the save instead", Name(a_cls));
				return nullptr;
			}
			ref->Disable();
			g_chest[a_cls] = ref->GetFormID();
			logger::info("classes: {}'s chest made ({:08X})", Name(a_cls), ref->GetFormID());
			return ref.get();
		}
		// (Noah: "make each class use one inventory for each player so a player can mix and match their setup" - "Keep
		// everything"; old saves: "Move into inventory") a class change no longer puts anything away: weapons, armour and
		// spells all stay with you. What older saves put away for another class (its chest, what the save held for it, its
		// altar spells and their levels, the altar's other spells, other spells, its blessings) comes back into your pack
		bool g_mergeDone = false;
		void MergeStashes()
		{
			auto* p = RE::PlayerCharacter::GetSingleton();
			if (!p || !p->Is3DLoaded() || !p->GetParentCell()) return;
			g_mergeDone = true;
			int items = 0, spells = 0;
			for (int c = 0; c < 4; ++c) {
				if (auto* chest = ChestOf(c, false)) {
					struct Move { RE::TESBoundObject* obj; std::int32_t count; RE::ExtraDataList* x; };
					std::vector<Move> moves;
					for (auto& [obj, e] : chest->GetInventory()) {
						if (!obj || e.first <= 0) continue;
						std::int32_t left = e.first;
						if (e.second && e.second->extraLists) {
							for (auto* x : *e.second->extraLists) {
								if (!x || left <= 0) continue;
								const std::int32_t n = std::max<std::int32_t>(1, x->GetCount());
								moves.push_back({ obj, std::min(n, left), x });
								left -= std::min(n, left);
							}
						}
						if (left > 0) moves.push_back({ obj, left, nullptr });
					}
					for (auto& m : moves) chest->RemoveItem(m.obj, m.count, RE::ITEM_REMOVE_REASON::kStoreInContainer, m.x, p), items += m.count;
				}
				for (auto [id, n] : g_held[c]) {
					if (auto* o = RE::TESForm::LookupByID<RE::TESBoundObject>(id); o && n > 0) p->AddObjectToContainer(o, nullptr, n, nullptr), items += n;
				}
				g_held[c].clear();
				for (auto [i, lv] : g_stash[c]) {
					if (!Arcana::Known(i)) Arcana::Give(i, false), ++spells;
					Arcana::SetLevel(i, std::max(lv, Arcana::Level(i)));
				}
				g_stash[c].clear();
				for (auto id : g_extra[c]) if (auto* sp = RE::TESForm::LookupByID<RE::SpellItem>(id); sp && !p->HasSpell(sp)) p->AddSpell(sp), ++spells;
				for (auto id : g_spellStash[c]) if (auto* sp = RE::TESForm::LookupByID<RE::SpellItem>(id); sp && !p->HasSpell(sp)) p->AddSpell(sp), ++spells;
				g_spellStash[c].clear();
				if (!g_perkStash[c].empty()) Perks::GiveBack(g_perkStash[c]), g_perkStash[c].clear();
				g_wornStash[c].clear();
			}
			if (items || spells) logger::info("classes: one inventory - {} items and {} spells put away for other classes are back in your pack", items, spells);
		}
		void Swap(int a_from, int a_to)
		{
			if (a_from == coffer::kSummoner && a_to != coffer::kSummoner) DismissSummons();
			if (a_to >= 0 && a_to < 4 && !g_kit[a_to]) GiveKit(a_to);   // (a class's starter kit the first time - added to what you carry)
			MergeStashes();
		}
	}

	// ---- (Noah: each class its own wonder weapon, mid and end game) never rolled: (Noah: "make the wonders harder to
	// obtain so players can't get over powered early on") once six cities are freed the class's secret quest wakes (src/
	// Eggs.cpp: a long hidden quest, step by step from city to city) and its end hands over the wonder. After Sovngarde
	// (MQ305 done) each one takes its full, Legendary form.
	//   Summoner     Horn of the Spectral Wyrm  Calling of the Conjurer's Spectral Dragon, 60 s (Legendary: it stays)
	//   Destruction  Tome of the Six Fires      one cast looses all six element ladders' top spells round you (Legendary: their runes and storms too)
	//   Ranger       Subsuming Vortex           (Noah) a purple bow: each arrow opens a black hole that drags the dead in, then bursts (Legendary: wider, stronger pull)
	//   Spellsword   Dragon Slayer              each hit carries the spell in your other hand (Legendary: a power attack sends it down the line)
	namespace
	{
		constexpr int kWonderSteps = 3, kWonderOpensAt = 6;  // (g_wStep: 0 shut, 1-3 its quest open, 4 won and taken up, 5 won - waiting on its pedestal)
		constexpr int kWonderTaken = kWonderSteps + 1, kWonderWaiting = kWonderSteps + 2;
		constexpr const char* kWonderName[4] = { "Bonelord's Greatblade", "Spectral Javelin", "Catalyst Wand", "Dragon Slayer" };  // (Noah: the Summoner's, Destruction's and the Alchemist's remade; 2026-11-21 Destruction's the Spectral Javelin - "you can obtain the staff of Magnus in base Skyrim")
		std::array<std::uint8_t, 4>  g_wStep{};    // per class: 0 not open, 1..3 the step under way, 4 earned
		std::array<std::uint16_t, 4> g_wKills{};
		std::array<std::uint32_t, 4> g_wTowns{};   // cities where a step was done (bits)
		std::unordered_map<RE::FormID, RE::FormID> g_lastHit;  // a foe -> what you last hit it with
		struct Blow { RE::FormID src = 0; bool power = false; std::chrono::steady_clock::time_point at{}; };
		std::unordered_map<RE::FormID, Blow> g_blow;   // a foe -> your last blow on it (kept past its death: Director's ragdoll reads it)
		std::unordered_set<RE::FormID> g_powerHit;  // foes your last blow on was a power attack (the Spellsword's resonance)
		std::unordered_map<RE::FormID, std::chrono::steady_clock::time_point> g_lastBlade;  // a foe -> when your blade last struck it
		std::unordered_map<RE::FormID, std::chrono::steady_clock::time_point> g_flaskMark;  // (the Alchemist) a foe -> when a flask's burst last caught it
		bool FlaskMarked(RE::Actor* a) { auto it = g_flaskMark.find(a->GetFormID()); return it != g_flaskMark.end() && std::chrono::steady_clock::now() - it->second < std::chrono::milliseconds(1500); }
		float g_tomeCool = 0, g_bladeCool = 0;
		float g_tomeHold = 0;  // (the Six Fires: their spells held at the top tier until it runs out)
		std::vector<std::pair<int, int>> g_tomeHeld;  // a spell and the level it had

		int FreedCount()
		{
			int n = 0;
			for (int t = 0; t < static_cast<int>(gen::kTowns.size()); ++t) n += Curse::Freed(t) ? 1 : 0;
			return n;
		}
		bool AfterSovngarde() { return Echo::DragonsSlain(); }  // (the story: the wonders' Legendary form - once the three dragons fall)
		RE::TESObjectWEAP* Soulcaller() { auto* f = Lookup(gen::kSoulcaller, gen::kPlugin); return f ? f->As<RE::TESObjectWEAP>() : nullptr; }  // (the Summoner's wonder now)
		RE::SpellItem* WyrmSpell() { auto* dh = RE::TESDataHandler::GetSingleton(); return dh ? dh->LookupForm<RE::SpellItem>(gen::kBoneHorn, gen::kPlugin) : nullptr; }  // (the Bone-Throne Horn)
		RE::TESObjectWEAP* Magnus() { auto* f = Lookup(0x035369, "Skyrim.esm"); return f ? f->As<RE::TESObjectWEAP>() : nullptr; }  // (Skyrim's own Staff of Magnus: its beam lent to the Soulcaller's and Flask Lock Pistols)
		RE::TESObjectWEAP* Javelin() { auto* f = Lookup(gen::kJavelinWeap, gen::kPlugin); return f ? f->As<RE::TESObjectWEAP>() : nullptr; }  // (Destruction's wonder: the Spectral Javelin)
		RE::SpellItem* TomeSpell() { auto* dh = RE::TESDataHandler::GetSingleton(); return dh ? dh->LookupForm<RE::SpellItem>(gen::kWonderTomeSpell, gen::kPlugin) : nullptr; }
		RE::TESObjectWEAP* Slayer() { auto* f = Lookup(gen::kSlayerWeap, gen::kPlugin); return f ? f->As<RE::TESObjectWEAP>() : nullptr; }  // (our own one-handed sword: the Ayleid Crystal Saber)
		RE::SpellItem* Myst(std::uint32_t a_id) { auto* f = Lookup(a_id, "MysticismMagic.esp"); return f ? f->As<RE::SpellItem>() : nullptr; }

		// the horn's dragon: a minute mid-game, after Sovngarde until it falls
		void TuneWyrm() {}  // (the Bone-Throne Horn is our own spell: its cost and cast set in the plugin)
		void CastFrom(RE::Actor* a_from, RE::SpellItem* a_sp, RE::Actor* a_at)
		{
			if (!a_from || !a_sp) return;
			Forms::CastOnce(a_from, a_sp, a_at, 1.0f, a_from);
		}
		std::vector<RE::Actor*> NearFoes(const RE::NiPoint3& a_at, float a_r, std::size_t a_max)
		{
			std::vector<std::pair<float, RE::Actor*>> v;
			for (auto h : Director::AliveHandles()) {
				auto a = h.get();
				if (!a || a->IsDead()) continue;
				// (Noah, Dec 22, 19:30: "the area of damage ... is the size of the visual") from the nearest of its body, feet to head, not from its feet:
				// what the effect is seen to touch, it hurts (Gun::BodyDist, as every blast of ours measures)
				if (const float d = Gun::BodyDist(a.get(), a_at); d < a_r) v.push_back({ d, a.get() });
			}
			std::sort(v.begin(), v.end(), [](auto& x, auto& y) { return x.first < y.first; });
			std::vector<RE::Actor*> out;
			for (auto& [d, a] : v) { if (out.size() >= a_max) break; out.push_back(a); }
			return out;
		}

		void GrantWonder(int a_cls, bool a_own = true)
		{
			auto* p = RE::PlayerCharacter::GetSingleton();
			if (!p) return;
			switch (a_cls) {
			case coffer::kSummoner:   // (Noah: the Summoner's wonder "a staff from the weapons mod" - the Soulcaller's Staff)
				GiveItem(p, Soulcaller(), 1, true);
				break;
			case coffer::kDestruction:
				GiveItem(p, Javelin(), 1, true);
				break;
			case coffer::kAlchemist:
				GiveFlask(6);
				break;
			case coffer::kSpellsword:
				GiveItem(p, Slayer(), 1, true);
				break;
			}
		if (a_own) g_wStep[a_cls] = kWonderTaken;   // (a friend's, lent from its pedestal: its quest stays theirs)
			Forms::Play(gen::Sound::shout_learned);
			static constexpr const char* kText[4] = {   // (Noah, 2026-11-12: short and to the point)
				"Hold to cast: each of the dead the beam kills gives a soul. Every 20 souls: a spectral sabre cat for 45 s (max 3).",
				"Hold its beam on the dead: it drains them and feeds your magicka, and erupts where it ends.",
				"Hold attack: one beam of all six brews braided - every debuff of the six on the dead it holds.",
				"Light: a golden fireball, 2x damage to dragons. Heavy: 5 s of golden fireballs on the dead within 20 m." };
			std::string up(kWonderName[a_cls]);
			for (auto& ch : up) ch = static_cast<char>(std::toupper(static_cast<unsigned char>(ch)));
			Hud::Lore(up, kText[a_cls], 12.0f);
			logger::info("classes: wonder {} earned", kWonderName[a_cls]);
		}

	}


	int  Get() { return g_class.load(); }
	bool Open() { return g_open.load(); }
	int  Selected() { return g_sel.load(); }
	bool Switching() { return g_switching.load(); }
	std::string_view Name(int a_cls) { return a_cls >= 0 && a_cls < 4 ? coffer::kClassName[a_cls] : "None"; }
	int  SwitchCost() { return 10000; }   // (Noah, Dec 10: "Can you make the class change cost 10k cursed essence?"; Nov 27 it was 20k)

	void OpenPicker(bool a_switch)
	{
		g_switching = a_switch;
		g_sel = std::max(0, g_class.load());
		g_open = true;
		Hud::Banner(a_switch ? "Choose your new class" : "Choose your class", 3.0f);
	}

	// (Noah: "the second will be the class guide after selecting a class") the class's guide book, in your pack once
	namespace
	{
		RE::TESObjectBOOK* Guide(int a_cls)
		{
			auto* dh = RE::TESDataHandler::GetSingleton();
			return dh && a_cls >= 0 && a_cls < 4 ? dh->LookupForm<RE::TESObjectBOOK>(gen::kClassGuides[a_cls], gen::kPlugin) : nullptr;
		}
		void TakeGuides()
		{
			auto* p = RE::PlayerCharacter::GetSingleton();
			if (!p) return;
			auto* dh = RE::TESDataHandler::GetSingleton();
			std::vector<RE::TESObjectBOOK*> books;
			for (int c = 0; c < 4; ++c) if (auto* b = Guide(c)) books.push_back(b);
			if (auto* b = dh->LookupForm<RE::TESObjectBOOK>(gen::kGuideBook, gen::kPlugin)) books.push_back(b);   // (the old Survivor's Guide)
			for (auto* b : books) {
				if (const int n = p->GetItemCount(b); n > 0) {
					p->RemoveItem(b, n, RE::ITEM_REMOVE_REASON::kRemove, nullptr, nullptr);
					logger::info("classes: {} taken back - The Curse of Alduin holds every class's pages", b->GetName());
				}
			}
		}
		[[maybe_unused]] bool GiveGuide(int a_cls)
		{
			auto* p = RE::PlayerCharacter::GetSingleton();
			auto* b = Guide(a_cls);
			if (!p || !b || p->GetItemCount(b) > 0) return false;
			p->AddObjectToContainer(b, nullptr, 1, nullptr);
			logger::info("classes: {} added", b->GetName());
			return true;
		}
	}

	void Choose(int a_cls)
	{
		if (a_cls < 0 || a_cls >= 4) return;
		const int from = g_class.load();
		if (g_switching && a_cls == from) {
			g_open = false;
			return;
		}
		if (g_switching && !Points::Spend(SwitchCost())) {
			return;
		}
		g_class = a_cls;
		if (from >= 0 && from != a_cls) Perks::RefundOtherClasses(a_cls);
		Purge();
		Swap(from, a_cls);
		g_open = false;
		g_closedAt = std::chrono::steady_clock::now();
		Forms::Play(gen::Sound::sx_class_chosen);   // (his Sounds tab: your class chosen, its kit into your pack)
		{ std::string u(coffer::kClassName[a_cls]); for (auto& ch : u) ch = static_cast<char>(std::toupper(static_cast<unsigned char>(ch))); Hud::Banner(u, 4.0f); }
		// (Noah: "since the curse of Alduin book contains everything for the classes and the lore remove the class path books so
		// everyone just gets the curse of Alduin book") your class's pages are a tab in it
		TakeGuides();
		logger::info("classes: {} -> {}{}", Name(from), Name(a_cls), g_switching ? " (switched at an altar)" : "");
		// (Noah, Nov 28: "when my character died and went back to my save before I selected my class, it still thinks I have the
		// summoner class selected ... and I can't reselect it" - the log: the class's save was written a moment after the choice,
		// before the kit was claimed and the set put on; his pick: "Save after the gear") the starting kit and the set come straight
		// into your pack, worn, and the save is made after them
		// (Noah, Dec 14: "When new players select a class they should have to collect their starting kit items from the echo alter so make a
		// selection option that says Collect Starting Kit under the class change button in the your kit tab ... When a player collects the kit
		// it should not automatically be equipped because I think that's breaking some things like invisible weapons") nothing comes on
		// its own: the altar opens on Your Kit with Collect Starting Kit first (Shops' g_pickAltar), and what's collected goes into your
		// pack unequipped
		logger::info("classes: {} chosen - its starting kit waits in Your Kit", Name(a_cls));
		Hud::Lore("THE CURSE OF ALDUIN", "Collect your starting kit at the Echo Altar, under Your Kit. Your class's path is a tab in The Curse of Alduin, in your pack under Books (F1).", 9.0f);
		// (Noah, Dec 14: "When I died and respawned it make my players wrists invisible again maybe make the first auto save happen 10s after
		// selecting a class") the class's save 10 s after the choice, once the world has settled
		Tasks::Later(10.0f, [a_cls] { if (g_class.load() == a_cls) Party::CheckpointSave(std::string(coffer::kClassName[a_cls]) + " chosen"); });
	}

	// a new character, out of the creator: the picker
	void OnNewCharacter()
	{
		// (Noah: "the class chooser built into the Echo Altar") no pop-up: the altar is where a class is chosen
		if (g_class.load() < 0) Hud::Banner("Go to Riverwood's Echo Altar and choose your class", 6.0f);
	}
	// a save loaded with no class yet (older saves): the picker too
	void OnWorldReady()
	{
		TakeGuides();  // (a save from before: the class path books taken back - The Curse of Alduin holds them all)
		// (Noah: "it only lets me equip a helmet and boots") the kit and the underwear went on locked in older builds: each
		// worn piece is taken off and put back on, free to change
		// (Dec 11, the stability pass: the game locked up 5 s after a save loaded, its main thread waiting on itself, right after this
		// ran - every piece taken off and put back on at once, each applied on the spot, while the world was still settling) now a
		// moment after the load, through Skyrim's own equip queue, never applied on the spot
		Tasks::Later(2.5f, [] {
			auto* p = RE::PlayerCharacter::GetSingleton();
			auto* em = RE::ActorEquipManager::GetSingleton();
			if (!p || !em || !p->Is3DLoaded() || p->IsDead()) return;
			std::vector<RE::TESBoundObject*> worn;
			for (auto& [obj, e] : p->GetInventory([](RE::TESBoundObject& o) { return o.IsArmor(); })) {
				if (obj && e.second && e.second->IsWorn()) worn.push_back(obj);
			}
			for (auto* o : worn) em->UnequipObject(p, o, nullptr, 1, nullptr, true, true, false, false);
			for (auto* o : worn) em->EquipObject(p, o, nullptr, 1, nullptr, true, false, false, false);
			if (!worn.empty()) logger::info("classes: {} worn pieces put back on unlocked (queued)", worn.size());
		});
		// (his pick, "Save after the gear": loading it gives back anything missing) what the class owns and isn't in your pack
		// comes back a moment after the load
		// (Dec 14: nothing comes on its own any more - what the class owns and isn't in your pack waits in Your Kit to be collected)
		if (g_class.load() < 0 && Save::Flag(Save::kFlagStarted)) Hud::Banner("Choose your class at an Echo Altar", 6.0f);
	}

	// (each class grows its own way) a kill trains the ladders of what you hold: the spell in each hand for Destruction and
	// the Spellsword, and your summons' kills (or your own, a summon spell in hand) for the Summoner
	void SlayerKill();
	void GreatbladeKill(RE::Actor* a_dying);   // (below, with the Bonelord)
	// (Noah, Dec 14, E1/E2: "Skyrim's own skills by type") the skill a kill by this weapon or spell of ours levels: two-handed ->
	// Two-Handed, one-handed -> One-Handed, the javelin -> Archery, a wand or a spell -> its magic school
	RE::ActorValue SkillOf(RE::TESForm* a_f)
	{
		if (!a_f) return RE::ActorValue::kNone;
		if (auto* w = a_f->As<RE::TESObjectWEAP>()) {
			if (std::string_view(w->GetName()).find("Javelin") != std::string_view::npos) return RE::ActorValue::kArchery;
			switch (w->weaponData.animationType.get()) {
			case RE::WEAPON_TYPE::kTwoHandSword: case RE::WEAPON_TYPE::kTwoHandAxe: return RE::ActorValue::kTwoHanded;
			case RE::WEAPON_TYPE::kBow: case RE::WEAPON_TYPE::kCrossbow: return RE::ActorValue::kArchery;
			case RE::WEAPON_TYPE::kStaff: {
				if (auto* e = w->formEnchanting) for (auto* ef : e->effects) if (ef && ef->baseEffect) return ef->baseEffect->data.associatedSkill;
				return RE::ActorValue::kDestruction;
			}
			default: return RE::ActorValue::kOneHanded;
			}
		}
		if (auto* s = a_f->As<RE::MagicItem>()) for (auto* ef : s->effects) if (ef && ef->baseEffect && ef->baseEffect->data.associatedSkill != RE::ActorValue::kNone) return ef->baseEffect->data.associatedSkill;
		return RE::ActorValue::kNone;
	}
	// a two-handed weapon of ours levels Two-Handed, whatever record it was made from (the scythe levelled One-Handed - E2)
	void FitSkill(RE::TESObjectWEAP* a_w)
	{
		if (!a_w) return;
		const auto t = a_w->weaponData.animationType.get();
		if (t == RE::WEAPON_TYPE::kTwoHandSword || t == RE::WEAPON_TYPE::kTwoHandAxe) a_w->weaponData.skill = RE::ActorValue::kTwoHanded;
		else if (t == RE::WEAPON_TYPE::kOneHandSword || t == RE::WEAPON_TYPE::kOneHandAxe || t == RE::WEAPON_TYPE::kOneHandMace || t == RE::WEAPON_TYPE::kOneHandDagger) a_w->weaponData.skill = RE::ActorValue::kOneHanded;
	}
	namespace { void RaiseFallen(RE::Actor* a_dying); void RisenLook(RE::Actor* a_a, float a_secs); }   // (Dec 18, below)
	void OnKill(bool a_bySummon, RE::Actor* a_dying, RE::Actor* a_killer)
	{
		NecroFell(a_dying, a_bySummon);
		if (auto* pc = RE::PlayerCharacter::GetSingleton(); pc && a_dying && !a_bySummon && (a_killer == pc || !a_killer)) {   // (Dec 14, E1/E2/I4: a little skill XP a kill)
			RE::TESForm* by = nullptr;
			if (auto it = g_lastHit.find(a_dying->GetFormID()); it != g_lastHit.end()) by = RE::TESForm::LookupByID(it->second);
			if (!by) by = pc->GetEquippedObject(false);
			if (const auto av = SkillOf(by); av != RE::ActorValue::kNone) Events::OurSkillXp(av, 1.5f);
		}
		if (auto* pc = RE::PlayerCharacter::GetSingleton(); a_dying && !a_bySummon && (a_killer == pc || !a_killer)) GreatbladeKill(a_dying);
		if (auto* pc = RE::PlayerCharacter::GetSingleton(); a_dying && !a_bySummon && (a_killer == pc || !a_killer)) RaiseFallen(a_dying);   // (Dec 18: Raise the fallen)   // (Dec 13 on film: our own blows' kills come with no killer - "died to nobody - paid as your kill" - and never counted)
		if (auto* pc = RE::PlayerCharacter::GetSingleton(); pc && a_dying) {   // (Dec 24: the perks a fall sets off)
			auto it = g_lastHit.find(a_dying->GetFormID());
			Perks::OnFell(a_dying, !a_bySummon && it != g_lastHit.end() && SpellswordBlade() && it->second == SpellswordBlade()->GetFormID());
		}
		if (a_dying && !a_bySummon) ShoutKill(a_dying);   // (Dec 22: a Doomcaller shout's kill)
		Picks::FireAsh(a_dying);   // (his fire death: to ash)
		if (a_dying && !a_bySummon) {
			if (auto it = g_lastHit.find(a_dying->GetFormID()); it != g_lastHit.end()) { auto* by = RE::TESForm::LookupByID(it->second); MovesKill(a_dying, by), DoomKill(by); }   // (DoomKill: Rising Voice, Doom)
			else if (auto* pc = RE::PlayerCharacter::GetSingleton(); pc && a_killer == pc) {   // (the wand's motes and beam strike by no blow of their own)
				if (auto* eq = pc->GetEquippedObject(false); eq && SwordClass(eq) == 1) MovesKill(a_dying, eq);
			}
		}   // (the class Specials that count kills)
		// (the class guide: the Summoner alone lent the party nothing) a Summoner in your party: each of your kills heals you 2%
		if (g_class.load() != coffer::kSummoner && Kit::PartyHas(coffer::kSummoner)) {
			if (auto* p = RE::PlayerCharacter::GetSingleton(); p && !p->IsDead()) {
				auto* av = p->AsActorValueOwner();
				av->RestoreActorValue(RE::ActorValue::kHealth, av->GetPermanentActorValue(RE::ActorValue::kHealth) * 0.02f);
			}
		}
		// (Noah, 2026-11-26: the Deaths tab, "Soul torn out") a kill by shadow, spirit or arcane - the Keyhammer, Mistblade, Nightcaller's
		// Scythe, Arcane Maul, Silver Reaping Scythe, Bonereaper, Soulcaller's Staff, the Shadowflame Scythe and the Carian Wand - tears the
		// soul out of the body
		if (a_dying && !a_bySummon) {
			if (auto it = g_lastHit.find(a_dying->GetFormID()); it != g_lastHit.end()) {
				static std::unordered_set<RE::FormID> shadow;
				if (shadow.empty()) {
					if (auto* dh = RE::TESDataHandler::GetSingleton()) {
						for (std::uint32_t id : { 0xE87u, 0xE88u, 0xE8Fu, 0xE90u, 0xEF0u, 0xEF1u, 0xF12u })
							if (auto* w = dh->LookupForm<RE::TESObjectWEAP>(id, gen::kPlugin)) shadow.insert(w->GetFormID());
					}
					shadow.insert(0);   // (looked once)
				}
				const auto w = it->second;
				const bool cls = (ClassWeapon(1) && ClassWeapon(1)->GetFormID() == w) || (ClassWeapon(2) && ClassWeapon(2)->GetFormID() == w);
				if (w && (shadow.contains(w) || cls)) Picks::SoulTorn(a_dying);
			}
		}
		int killHow = -1;
		// (Dragonbreaker) a kill made by the Dragon Slayer feeds it an ember
		if (a_dying && !a_bySummon) if (auto it = g_lastHit.find(a_dying->GetFormID()); it != g_lastHit.end() && Slayer() && it->second == Slayer()->GetFormID()) SlayerKill();
		// the wonder trial: what made the kill
		if (const int c = g_class.load(); c >= 0) {
			int& how = killHow;  // 0 summon, 1 destruction spell, 2 a flask (the Alchemist), 3 melee
			auto* p = RE::PlayerCharacter::GetSingleton();
			RE::TESForm* src = nullptr;
			if (a_dying) {
				if (auto it = g_lastHit.find(a_dying->GetFormID()); it != g_lastHit.end()) src = RE::TESForm::LookupByID(it->second);
			}
			if (a_bySummon) how = 0;
			else if (auto* mi = src ? src->As<RE::MagicItem>() : nullptr) how = (mi->GetAssociatedSkill() == RE::ActorValue::kDestruction || (Arcana::IndexOf(src) >= 0 && Arcana::ClassOf(Arcana::IndexOf(src)) == coffer::kDestruction)) ? 1 : -1;
			else if (auto* w = src ? src->As<RE::TESObjectWEAP>() : nullptr) how = IsRangerWeapon(w) ? -1 : 3;  // (a bow or crossbow of Skyrim's: no class's kill)
			else if (p) {
				for (int h : Arcana::Hands()) if (h >= 0 && Arcana::ClassOf(h) == coffer::kDestruction) how = 1;
			}
			// (the Alchemist) caught in one of your flasks' bursts a moment ago: a flask kill
			if (c == coffer::kAlchemist && a_dying && FlaskMarked(a_dying)) how = 2;
			// a blade struck it within the last second and a half: a melee kill, whatever spell rode the blade after it
			if (how != 0 && how != 2 && a_dying) {
				if (auto it = g_lastBlade.find(a_dying->GetFormID()); it != g_lastBlade.end() && std::chrono::steady_clock::now() - it->second < std::chrono::milliseconds(1500)) how = 3;
			}
			int element = -1;
			if (const int ci = src ? Arcana::IndexOf(src) : -1; ci >= 0) element = coffer::kSpells[ci].element;
			// (Noah, 2026-11-11: "Any class, all 4 quests") the wonders' quests hear every kind of kill, whoever's class it is:
			// 0 by your summons, 1 by Destruction (its element), 2 by a flask, 3 by a blade
			{
				int any = how;
				if (a_dying && any != 0 && FlaskMarked(a_dying)) any = 2;
				if (any < 0 && p) for (int h : Arcana::Hands()) if (h >= 0 && Arcana::ClassOf(h) == coffer::kDestruction && src && src->As<RE::MagicItem>()) any = 1;
				int el = element;
				if (any == 1 && el < 0) for (int h : Arcana::Hands()) if (h >= 0 && Arcana::ClassOf(h) == coffer::kDestruction) el = coffer::kSpells[h].element;
				if (any >= 0) Eggs::OnClassKill(any, el);
			}
			const float dist = a_dying && p ? a_dying->GetPosition().GetDistance(p->GetPosition()) : 0.0f;
			if (how >= 0) Curse::OnClassKill(how, element, dist);
			// (the class sets' powers) the Arcane Conjurer's Tier III: your summons' kills heal you a little; the Gondorian's
			// Tier III: a kill from 30 m or more puts stamina back
			if (p && !p->IsDead()) {
				auto* av = p->AsActorValueOwner();
			}
			// (the Battle-mage Set, Tier II: each spell kill gives back a little magicka)
			if (p && !p->IsDead() && how == 1 && c == coffer::kDestruction && Kit::ArmourTier(c) >= 2) {
				auto* av = p->AsActorValueOwner();
				av->RestoreActorValue(RE::ActorValue::kMagicka, av->GetPermanentActorValue(RE::ActorValue::kMagicka) * 0.04f);
			}
			if (how >= 0) Perks::OnClassKill(how, a_dying);  // (the class perks: Soul-Tether, Ember Heart, Mana-Siphon, Spellbinder)
		}
		// (Noah, 2026-11-11: "Any class, all 4 quests") once six cities are free every path's secret wakes, for whoever plays -
		// your own class's first (Eggs: one under way at a time), then the others
		if (g_class.load() >= 0) {
			bool woke = false;
			for (int c2 = 0; c2 < 4; ++c2) {
				if (g_wStep[c2] >= 1 && g_wStep[c2] <= kWonderSteps && FreedCount() < kWonderOpensAt && !Echo::HallOpen() && !Eggs::DevOpen()) g_wStep[c2] = 0;  // (the audit: never in a new cycle begun at the Seat)  // (an old save's three-city trial: shut again until six)
				if (g_wStep[c2] == 0 && FreedCount() >= kWonderOpensAt) g_wStep[c2] = 1, woke = true;
			}
			if (woke) {
				Forms::Play(gen::Sound::quest_start);
				Hud::Lore("THE FOUR SECRETS",
					"Six cities are free, and the four wonders stir somewhere beneath the Echo Altars - the Bonelord's Greatblade, the Spectral Javelin, the Catalyst Wand and the Dragon Slayer. Any of you may win any of them. Nobody will tell you how. Stand at a freed altar and read its whispers.", 12.0f);
			}
		}
		// (Noah's plan, the Spellsword's resonance) its touch spells climb on melee kills only - a power attack counts twice
		// (Noah: "make kills count after the forge opens") nothing counts toward a climb before three altars are freed
		const bool forgeOpen = FreedCount() >= 3 || Gun::TestKitOn();
		const bool power = a_dying && g_powerHit.contains(a_dying->GetFormID());
		auto handsNow = Arcana::Hands();
		if (g_class.load() == coffer::kSpellsword && handsNow[0] < 0 && handsNow[1] < 0) handsNow[0] = BladeSpell();  // (a two-handed blade: the spell it carries)
		// (the classes' growth: a summon's kill trained whatever was in your hands) it trains the family that called it up
		if (a_bySummon && forgeOpen) {
			if (const int fam = SummonFamily(a_killer); fam >= 0) {
				auto& m = g_mastery[coffer::kSpells[fam].ladder];
				m = static_cast<std::uint16_t>(std::min(60000, m + 1));
				handsNow = { -1, -1 };
			}
		}
		for (int h : handsNow) {
			if (!forgeOpen) break;
			if (h < 0) continue;
			const int cls = Arcana::ClassOf(h);
			if (a_bySummon && cls != coffer::kSummoner) continue;
			if (cls == coffer::kSpellsword && killHow != 3) continue;
			auto& m = g_mastery[coffer::kSpells[h].ladder];
			const int add = cls == coffer::kSpellsword && power ? 2 : 1;
			m = static_cast<std::uint16_t>(std::min(60000, m + add));
		}
		if (a_dying) g_powerHit.erase(a_dying->GetFormID());
	}
	int Mastery(int a_index) { return a_index >= 0 && a_index < static_cast<int>(coffer::kSpells.size()) ? g_mastery[coffer::kSpells[a_index].ladder] : 0; }
	// kills a ladder needs before its next rung can be raised: 25 to rung 2, 60 to rung 3, 120 to the Legendary
	// (the consistency pass: a short ladder's Legendary came after 25 kills and 5,000) the Legendary rung always asks the most
	// (the Spellsword review: Dragon Slayer is two-handed - with it no spell could be held, so its own power, the resonance,
	// the trial and the climbs all stopped) the spell your blade carries: the Spellsword spell in a hand, or - with a
	// two-handed blade - the last one you held
	int BladeSpell()
	{
		static int remembered = -1;
		const auto h = Arcana::Hands();
		for (int i : { h[0], h[1] }) {
			if (i >= 0 && Arcana::ClassOf(i) == coffer::kSpellsword) return remembered = i;
		}
		auto* p = RE::PlayerCharacter::GetSingleton();
		auto* w = p ? p->GetEquippedObject(false) : nullptr;
		auto* wp = w ? w->As<RE::TESObjectWEAP>() : nullptr;
		const bool twoHands = wp && (wp->IsTwoHandedSword() || wp->IsTwoHandedAxe());
		// (the classes' growth: the bound spell) a spellshield raised in the left keeps the last spell on the blade
		auto* l = p ? p->GetEquippedObject(true) : nullptr;
		auto* sh = l ? l->As<RE::TESObjectARMO>() : nullptr;
		const bool shield = sh && sh->IsShield() && sh->GetFile(0) && std::string_view(sh->GetFile(0)->GetFilename()) == "Spellsword.esp";
		if ((twoHands || shield) && remembered >= 0 && Arcana::Known(remembered)) return remembered;
		return -1;
	}
	// (the classes' growth) the summon family an actor of yours came from: its creature's form, or its name, against what
	// each Summoner spell calls up (-1: none of the altar's)
	int SummonFamily(RE::Actor* a_actor)
	{
		static std::unordered_map<RE::FormID, int> byForm;
		static std::unordered_map<std::string, int> byName;
		static bool built = false;
		if (!built) {
			built = true;
			for (int i = 0; i < static_cast<int>(coffer::kSpells.size()); ++i) {
				if (coffer::kSpells[i].cls != coffer::kSummoner) continue;
				auto* sp = Arcana::Spell(i);
				if (!sp) continue;
				for (auto* e : sp->effects) {
					auto* m = e ? e->baseEffect : nullptr;
					if (!m || m->GetArchetype() != RE::EffectArchetypes::ArchetypeID::kSummonCreature || !m->data.associatedForm) continue;
					byForm[m->data.associatedForm->GetFormID()] = i;
					if (const char* n = m->data.associatedForm->GetName(); n && *n) byName[n] = i;
				}
			}
		}
		auto* base = a_actor ? a_actor->GetActorBase() : nullptr;
		if (!base) return -1;
		if (auto it = byForm.find(base->GetFormID()); it != byForm.end()) return it->second;
		if (const char* n = a_actor->GetName(); n && *n) {
			if (auto it = byName.find(n); it != byName.end()) return it->second;
		}
		return -1;
	}
	int MasteryNeed(int a_index)
	{
		const int next = Arcana::NextRung(a_index);
		if (next < 0 || Arcana::TierOf(next) >= 3) return 120;  // (a Legendary, and each Ascend after it)
		const int r = Arcana::RungOf(a_index);
		return r <= 1 ? 25 : 60;
	}
	void SpendMastery(int a_index)
	{
		if (a_index >= 0 && a_index < static_cast<int>(coffer::kSpells.size())) g_mastery[coffer::kSpells[a_index].ladder] = 0;
	}

	namespace { void EndThrall(RE::Actor* a); }
	namespace { std::mutex g_lineLock; std::string g_line; std::vector<std::string> g_progress; int g_progressCls = -1; CodexSnap g_codexSnap; }
	std::string WonderLineNow();
	// (Noah: "a guide book for each class that tracks progression") the class guide's live page: built here once a second
	// (the game's own thread), read by the Codex when the book is open
	std::vector<std::string> ProgressNow()
	{
		std::vector<std::string> out;
		const int c = g_class.load();
		auto* p = RE::PlayerCharacter::GetSingleton();
		if (c < 0 || !p) return out;
		const int freed = FreedCount();
		std::string towns;
		for (int t = 0; t < static_cast<int>(gen::kTowns.size()); ++t) {
			if (Curse::Freed(t)) towns += (towns.empty() ? "" : ", ") + std::string(gen::kTowns[t]);
		}
		out.push_back(fmt::format("<b>Echo Altars freed: {} of {}</b>{}", freed, gen::kTowns.size(), towns.empty() ? std::string(" - none yet. Start with Riverwood's altar.") : " (" + towns + ")."));
		// (the consistency pass: every class was told of a Legendary row only the Summoner has) the forge's gates, as they are
		// (Noah, 2026-11-11: the night locks) each tier also waits for its night: I from 3, II from 7, III from 12, Ascends from 18
		const auto gate = [&](int a_tier, int a_cities) {
			const bool c = freed >= a_cities, n = !Kit::NightLocked(a_tier);
			if (c && n) return std::string("<b>open</b>");
			std::string w;
			if (!c) w = fmt::format("{} freed cities ({} to go)", a_cities, a_cities - freed);
			if (!n) w += (w.empty() ? "" : " and ") + fmt::format("night {}", Kit::NightGate(a_tier));
			return "at " + w;
		};
		out.push_back(fmt::format("Your kit's tiers (the Echo Altar): Tier I: {}. Tier II: {}. Tier III (Legendary): {}. Ascends: {}. Your armor set's damage reduction: +{:.0f}%. Perk slots open on nights 3, 7, 12 and 18 ({} of {} open).",
			gate(1, 0), gate(2, 2), gate(3, 4), gate(4, 6), Kit::ArmorResist() * 100.0f, Perks::SlotsNow(), gen::kMaxPerks));
		// the spells you carry: where each stands on its ladder, and the kills it still needs
		bool any = false;
		for (int i : Arcana::Carried()) {
			if (Arcana::ClassOf(i) != c) continue;
			any = true;
			const int r = Arcana::RungOf(i), n = Arcana::Rungs(i), next = Arcana::NextRung(i);
			if (next < 0) {
				out.push_back(fmt::format("<b>{}</b> ({} ladder) - rung {} of {}: <b>Legendary</b>, the top of its ladder.", Arcana::Name(i), Arcana::LadderName(i), r, n));
			} else {
				const int have = std::min(Mastery(i), MasteryNeed(i)), need = MasteryNeed(i);
				out.push_back(fmt::format("<b>{}</b> ({} ladder) - rung {} of {}. Kills toward <b>{}</b>: {} / {}{}", Arcana::Name(i), Arcana::LadderName(i), r, n,
					Arcana::Name(next), have, need, have >= need ? " - ready: raise it at an altar's forge" : freed < 3 ? " (kills count once the forge opens)" : ""));
			}
		}
		if (!any && c != coffer::kAlchemist) out.push_back("You carry none of your class's altar spells right now - call one at an Echo Altar.");
		switch (c) {
		case coffer::kSummoner:
			{
				int cap = 1;
				for (int k = 8; k >= 2; --k) {
					if (auto* perk = RE::TESDataHandler::GetSingleton()->LookupForm<RE::BGSPerk>(gen::kSummonCapPerks[k - 2], gen::kPlugin); perk && p->HasPerk(perk)) { cap = k; break; }
				}
				out.push_back(fmt::format("<b>Summon slots: {}.</b> The Necromancer Set gives them: 1 at Base, 2 at Tier I, 3 at Tier II, 4 at Legendary. Pack Leader Mead adds one more.", cap));
			}
			break;
		case coffer::kDestruction:
			out.push_back("Six spells, each growing to Legendary: Fireball, Ice Lance, Chain Lightning, Arcane Missiles, Sunbeam and Void Rift. The same spell in both hands casts stronger.");
			break;
		case coffer::kAlchemist:
			break;
		case coffer::kSpellsword:
			{
				// (the audit: the old two-hander's Enchantment Powers line) your blade's tier
				const int bt = Kit::TierOfWeapon(SpellswordBlade());
				static constexpr const char* kTierName[4] = { "Base", "Tier I", "Tier II", "Tier III - Legendary" };
				out.push_back(bt < 0 ? std::string("<b>Your blade:</b> not yet upgraded.")
				                     : bt <= 3 ? fmt::format("<b>Your blade:</b> {}.", kTierName[bt]) : fmt::format("<b>Your blade:</b> Legendary, Ascend {}.", bt - 3));
			}
			break;
		}
		// the class's own perks
		std::string perks;
		for (int i = 0; i < static_cast<int>(gen::kPerks.size()); ++i) {
			if (gen::kPerkClass[i] != c) continue;
			perks += (perks.empty() ? "" : ", ") + std::string(gen::kPerks[i].label) + (Save::PerkStacks(i) > 0 ? " (taken)" : "");
		}
		if (!perks.empty()) out.push_back("Your class's perks at the altar: " + perks + ".");
		out.push_back("<b>Wonder:</b> " + WonderLineNow() + ".");
		// (the story audit: nothing tracked Acts III and IV)
		if (Echo::WondersAll()) {
			const int m = Echo::DragonMask(), n = (m & 1) + ((m >> 1) & 1) + ((m >> 2) & 1);
			out.push_back(fmt::format("<b>Alduin's words silenced:</b> {} of 3{}.", n, n < 3 ? " - SLEN in the Reach, TIID at Labyrinthian, VO on Mount Anthor, each at night" : ""));
			if (Echo::CurseBroken()) out.push_back("<b>The Echo of Alduin:</b> slain - the curse is broken.");
			else if (Echo::EchoAwake()) out.push_back("<b>The Echo of Alduin:</b> waits on the summit of the Throat of the World, at night.");
			else if (n == 3) out.push_back("<b>The Echo of Alduin:</b> waits until every Echo Altar is awake.");
		}
		return out;
	}
	std::string WonderLineNow();
	void Tick()
	{
		static auto last = std::chrono::steady_clock::now();
		if (std::chrono::steady_clock::now() - last < std::chrono::seconds(1)) return;
		last = std::chrono::steady_clock::now();
		auto* p = RE::PlayerCharacter::GetSingleton();
		auto* dh = RE::TESDataHandler::GetSingleton();
		if (!p || !dh) return;
		if (static int purge = 0; ++purge % 3 == 0 && p->Is3DLoaded() && !ItemMenusOpen()) Purge();  // (the audit: never under the Magic menu)
		if (!g_mergeDone && p->Is3DLoaded() && !ItemMenusOpen() && Forms::IntroDone()) MergeStashes();   // (an older save's class stashes back into your pack)
		// (Noah: "the mutagen staff should cast like the staff of magnus" - "Same cast and beam") its enchantment's effect
		// takes the Staff of Magnus's beam: aimed, its projectile and its casting and hit art - the vials, their elements
		// and the damage stay ours (GauntletBeam.inl)
		// (Noah: "lets just make it a summon spell") the Call of the Violet Wyrm casts as a Conjuration spell: Skyrim's
		// Conjure Familiar's hand glow and sounds, in the Conjuration school
		if (static bool conj = false; !conj) {
			conj = true;
			auto* sp = WyrmSpell();
			auto* me = sp && !sp->effects.empty() && sp->effects[0] ? sp->effects[0]->baseEffect : nullptr;
			auto* fam = RE::TESForm::LookupByID<RE::SpellItem>(0x000640B6);   // Conjure Familiar
			auto* src = fam && !fam->effects.empty() && fam->effects[0] ? fam->effects[0]->baseEffect : nullptr;
			if (me && src) {
				me->data.associatedSkill = RE::ActorValue::kConjuration;
				me->data.castingArt = src->data.castingArt;
				me->data.castingSoundLevel = src->data.castingSoundLevel;
				me->effectSounds = src->effectSounds;
				logger::info("summoner: the Call of the Violet Wyrm casts as {}", src->GetFullName());
			}
		}
		// (Noah: the Soulcaller's Staff - Fulcimentum's Glass Staff, "the same casting animation as the staff of magnus") its look
		// the Glass Staff's, its held cast the Staff of Magnus's beam; an old Call of the Violet Wyrm taken back
		if (static bool soul = false; !soul) {
			soul = true;
			auto* sc = Soulcaller();
			auto* gf = Lookup(0x000808, "Fulcimentum - More Staves and Wands of Skyrim.esp");
			// (Noah, Nov 28: "all the models for our weapons to be made from us") our own model - a Dragon Priest's staff, a soul gem in its
			// claws (tools/classweapons.py); Fulcimentum's swings and sounds lent only while it is installed
			// (Noah, Dec 13: the Necromancer's wonder is the Bonelord's Greatblade now, from his picture - approved, "greatsword swings")
			// a two-handed greatsword with the Iron Greatsword's sounds; no enchantment, so the Soulcaller's beam never pours from it
			(void)gf;
			if (sc) {
				OurLook(sc, "CurseOfAlduin\\classweap\\soulcaller.nif", gen::kCwFirstSoul, nullptr, RE::WEAPON_TYPE::kTwoHandSword, true);
				sc->formEnchanting = nullptr, sc->amountofEnchantment = 0;
				sc->weaponData.reach = 1.3f, sc->weaponData.speed = 0.8f;
				for (const std::uint32_t k : { 0x01E716u, 0x06D930u, 0x06D932u, 0x01E711u }) if (auto* kw = RE::TESForm::LookupByID<RE::BGSKeyword>(k); kw && sc->HasKeyword(kw)) sc->RemoveKeyword(kw);
				if (auto* k = RE::TESForm::LookupByID<RE::BGSKeyword>(0x06D931); k && !sc->HasKeyword(k)) sc->AddKeyword(k);   // WeapTypeGreatsword
				if (auto* ref = RE::TESForm::LookupByID<RE::TESObjectWEAP>(0x0001359D); ref && ref->weaponData.animationType == RE::WEAPON_TYPE::kTwoHandSword) {   // (the Iron Greatsword's sounds)
					sc->attackSound = ref->attackSound, sc->attackSound2D = ref->attackSound2D, sc->attackFailSound = ref->attackFailSound;
					sc->equipSound = ref->equipSound, sc->unequipSound = ref->unequipSound, sc->impactDataSet = ref->impactDataSet;
				}
				sc->fullName = "Bonelord's Greatblade";
			}
			auto* mg = Magnus();
			auto* me = sc && sc->formEnchanting && !sc->formEnchanting->effects.empty() && sc->formEnchanting->effects[0] ? sc->formEnchanting->effects[0]->baseEffect : nullptr;
			auto* src = mg && mg->formEnchanting && !mg->formEnchanting->effects.empty() && mg->formEnchanting->effects[0] ? mg->formEnchanting->effects[0]->baseEffect : nullptr;
			if (me && src) {
				me->data.projectileBase = src->data.projectileBase, me->data.castingArt = src->data.castingArt;
				me->data.hitEffectArt = src->data.hitEffectArt, me->data.effectShader = src->data.effectShader;
				me->data.castingType = RE::MagicSystem::CastingType::kConcentration, me->data.delivery = RE::MagicSystem::Delivery::kAimed;
				// (Noah: "When using the soul caller staff, when I'm casting, it makes my screen blue" - and the Staff of Magnus
				// not either) the beam's hit explosion (ExplosionShockMass01) carries an image-space tint 7000 units wide, laid
				// on again with every hit while the beam is held; the beam and its sparks stay, the tint goes
				if (auto* pj = src->data.projectileBase; pj && pj->data.explosionType && pj->data.explosionType->imageSpaceModifying) {
					pj->data.explosionType->imageSpaceModifying = nullptr, pj->data.explosionType->data.imageSpaceRadius = 0.0f;
					logger::info("summoner: the Magnus beam's hit no longer tints the screen blue");
				}
			}
			logger::info("summoner: the Soulcaller's Staff wears the Glass Staff and casts the Staff of Magnus's beam");
		}
		if (auto* sp = WyrmSpell(); sp && p->HasSpell(sp)) { p->RemoveSpell(sp); logger::info("summoner: the Call of the Violet Wyrm taken back - the Soulcaller's Staff is the wonder now"); }
		// (Noah, Dec 10: the Flask Lock Pistol's beam is the six spells' own, poured from its barrel - GauntletBeam.inl: its staff
		// enchantment only lets Skyrim play the staff's held cast; the Staff of Magnus's beam it wore is gone)
		TuneCorrosion();
		TuneSpellswordGear();
		TickArmour();
		// (Noah: the flasks are items now, thrown for nothing) a character given the old flask spells: taken off
		for (const auto id : gen::kFlaskSpell) {
			if (auto* sp = RE::TESDataHandler::GetSingleton()->LookupForm<RE::SpellItem>(id, gen::kPlugin); sp && p->HasSpell(sp)) p->RemoveSpell(sp);
		}
		// (Noah: "for the destruction class there should only be a 1 second delay before the mana starts regenerating after
		// firing - 5 seconds is fine for the others"; "sprinting should cost a little more stamina for all players")
		if (auto* gs = RE::GameSettingCollection::GetSingleton()) {
			static float regenWas = -1.0f, sprintWas = -1.0f;
			if (auto* st = gs->GetSetting("fMagickaRegenDelay")) {
				if (regenWas < 0) regenWas = st->data.f;
				const float want = g_class.load() == coffer::kDestruction ? 1.0f : regenWas;
				if (st->data.f != want) st->data.f = want, logger::info("classes: magicka comes back {:.0f} s after a cast", want);
			}
			if (auto* st = gs->GetSetting("fSprintStaminaDrainMult")) {
				if (sprintWas < 0) sprintWas = st->data.f, st->data.f = sprintWas * 1.5f, logger::info("classes: sprinting drains stamina {:.1f} (was {:.1f})", st->data.f, sprintWas);
			}
		}
		// (Noah: the belt lantern is an item now) a character from before it is handed one, worn
		if (g_class.load() >= 0 && !g_lanternGiven && p->Is3DLoaded() && !ItemMenusOpen()) {
			GiveLantern(p);
			Hud::Banner("The Dragonborn Cloak's embers drift round you - take it off and it goes dark", 5.0f);
		}
		// (Noah: the Madness Sword for the Spellsword) a Spellsword from before it trades the Bolgan Sword for it, once
		if (static bool madGiven = false; !madGiven && g_class.load() == coffer::kSpellsword && p->Is3DLoaded() && !ItemMenusOpen()) {
			madGiven = true;
			auto* mad = SpellswordBlade();
			auto* bolgan = Lookup(0x065CAF, "mihailhighfantasypack.esp");
			auto* old = bolgan ? bolgan->As<RE::TESBoundObject>() : nullptr;
			if (mad && old && mad != old && p->GetItemCount(mad) == 0 && p->GetItemCount(old) > 0) {
				const bool held = p->GetEquippedObject(false) == old;
				p->RemoveItem(old, p->GetItemCount(old), RE::ITEM_REMOVE_REASON::kRemove, nullptr, nullptr);
				GiveItem(p, mad, 1, held);
				Hud::Banner("The Madness Sword is your blade now", 5.0f);
				logger::info("classes: the Bolgan Sword traded for the Madness Sword");
			}
		}
		auto* uiN = RE::UI::GetSingleton();
		const bool menus = !uiN || uiN->GameIsPaused() || uiN->IsMenuOpen(RE::InventoryMenu::MENU_NAME) || uiN->IsMenuOpen(RE::FavoritesMenu::MENU_NAME) || uiN->IsMenuOpen(RE::ContainerMenu::MENU_NAME) || uiN->IsMenuOpen(RE::BarterMenu::MENU_NAME);
		// (Noah: "all the weapons with enchantments shouldn't need a soul gem to recharge") what you hold never runs dry
		{
			auto* av = p->AsActorValueOwner();
			for (auto v : { RE::ActorValue::kRightItemCharge, RE::ActorValue::kLeftItemCharge }) {
				if (av->GetActorValue(v) < av->GetPermanentActorValue(v)) av->RestoreActorValue(v, av->GetPermanentActorValue(v));
			}
		}
		// (Noah) worn armour made only for the other body is taken off
		if (static int fitCheck = 0; ++fitCheck % 3 == 0 && p->Is3DLoaded() && !menus) {
			const bool fem = PlayerFemale();
			std::vector<RE::TESObjectARMO*> off;
			for (auto& [obj, data] : p->GetInventory()) {
				auto* a = obj ? obj->As<RE::TESObjectARMO>() : nullptr;
				if (a && data.second && data.second->IsWorn() && !Fits(a, fem)) off.push_back(a);
			}
			for (auto* a : off) {
				if (auto* em = RE::ActorEquipManager::GetSingleton()) em->UnequipObject(p, a, nullptr, 1, nullptr, false, false, false, true);
				logger::info("classes: {} taken off - it has no model for a {} body", a->GetName(), fem ? "woman's" : "man's");
			}
		}
		// (the shells the Spell-weapon row once gave - Flame Shield's 600 magicka and the like - are taken back)
		if (static bool shellsGone = false; !shellsGone && p->Is3DLoaded()) {
			shellsGone = true;
			for (std::uint32_t id : { 0x29265Eu, 0x29266Bu, 0x292664u, 0x292672u, 0x29265Du, 0x29266Cu, 0x292665u, 0x292673u, 0x209A73u }) {
				if (auto* sp = Myst(id); sp && p->HasSpell(sp)) {
					p->RemoveSpell(sp);
					logger::info("classes: {} taken back (the altar no longer gives the Mysticism shells)", sp->GetName());
				}
			}
		}
		// (the Summoner review) the three dragons' fall mid-session turns the Horn of the Spectral Wyrm Legendary at once, not at the next load
		// (the story audit: tuned while the co-save loaded, perhaps before the game's globals were back) checked every second
		if (static int was = -1; static_cast<int>(AfterSovngarde()) != was) {
			was = AfterSovngarde() ? 1 : 0;
			if (g_wStep[coffer::kSummoner] > kWonderSteps) TuneWyrm();
		}
		// (Noah: "random Dremora at the Echo Altar attack me and my summons") a conjured creature with no master - a summon
		// whose spell ended while it was out of the world, or a stand-in from before a load - crumbles instead of turning on you
		if (static int sweep = 0; ++sweep % 5 == 0 && Party::FriendCount() == 0) {  // (alone: a friend's summons show here masterless)
			static std::unordered_set<RE::FormID> g_masterless;
			std::unordered_set<RE::FormID> nowMasterless;
			for (auto& h : RE::ProcessLists::GetSingleton()->highActorHandles) {
				auto a = h.get();
				if (!a || a.get() == p || a->IsDead() || a->IsDisabled() || a->IsCommandedActor() || IsOwnSummon(a.get()) || Echo::IsAlly(a.get()) || Party::IsFriend(a.get())) continue;
				// (Noah, Dec 17: "a red explosion ... in front of the Inn door in riverwood" on a new character - Riverwood's own Embry,
				// whose record is marked summonable, was taken for a masterless summon and put away) a summon is always a reference
				// made in play (FF......), never one placed in the world
				if ((a->GetFormID() >> 24) != 0xFF) continue;
				auto* base = a->GetActorBase();
				if (!base || !base->IsSummonable()) continue;
				if (Director::IsRoundUndead(a.get()) || (base->GetFile(0) && std::string_view(base->GetFile(0)->GetFilename()) == gen::kPlugin)) continue;
				// (masterless on two sweeps running, five seconds apart: never a summon in its first moments)
				if (!g_masterless.contains(a->GetFormID())) {
					nowMasterless.insert(a->GetFormID());
					continue;
				}
				logger::info("classes: a masterless conjured {} ({:08X}) let go", a->GetName(), a->GetFormID());
				EndThrall(a.get());  // (put away a moment before it is deleted - never deleted the frame it is turned off)
			}
			g_masterless = std::move(nowMasterless);
		}
		// (Noah: "the weapons that contain a spell shouldn't need a soul gem - only the Echo Altar's, not Skyrim's own") an
		// altar weapon in either hand never runs dry: its charge is topped up each second
		for (const bool left : { false, true }) {
			auto* obj = p->GetEquippedObject(left);
			auto* w = obj ? obj->As<RE::TESObjectWEAP>() : nullptr;
			auto* file = w ? w->GetFile(0) : nullptr;
			if (!file || !w->formEnchanting) continue;
			const std::string_view fn = file->GetFilename();
			if (fn != "Spellsword.esp" && fn != "Light Greatswords.esp" && fn != "Ultra Greatswords.esp") continue;
			p->AsActorValueOwner()->RestoreActorValue(left ? RE::ActorValue::kLeftItemCharge : RE::ActorValue::kRightItemCharge, 1.0e6f);
			// (and on the item itself: the charge it carries in your pack)
			const float full = static_cast<float>(w->amountofEnchantment);
			for (auto& [item, data] : p->GetInventory([w](RE::TESBoundObject& a_o) { return &a_o == w; })) {
				if (!data.second || !data.second->extraLists) continue;
				for (auto* xl : *data.second->extraLists) {
					if (auto* xc = xl ? xl->GetByType<RE::ExtraCharge>() : nullptr; xc && full > 0 && xc->charge < full) xc->charge = full;
				}
			}
		}
		// (Noah: "a guided first night") a new character's first steps, each card shown once: the altar, septims, the night's
		// waves, the breath between them, and the first dawn
		if (p->Is3DLoaded() && Save::Flag(Save::kFlagMoved) && !Open()) {
			static float wait = 0;
			auto card = [&](int a_bit, const char* a_title, const char* a_text) {
				if (g_guide & (1 << a_bit)) return false;
				g_guide |= static_cast<std::uint8_t>(1 << a_bit);
				Hud::Lore(a_title, a_text, 11.0f);
				wait = 13.0f;  // (one card at a time)
				logger::info("guide: '{}' shown", a_title);
				return true;
			};
			struct { int wave = 0, round = 0; } hs;
			{
				std::scoped_lock l(Hud::Lock());
				hs.wave = Hud::Edit().wave, hs.round = Hud::Edit().round;
			}
			if ((wait -= 1.0f) <= 0) {
				const bool fighting = Director::Fighting();
				if (g_class.load() < 0) {
					card(0, "THE ECHO ALTAR", "Walk to Riverwood's Echo Altar and press Activate to choose your class. Every city has an altar: it is where you spend Cursed Essence on your kit, perks and upgrades.");
				} else if (!fighting && !(g_guide & 2)) {
					card(1, "CURSED ESSENCE", "Every hit and every kill on the dead earns Cursed Essence - your total sits in the bottom-left corner. Spend it at an Echo Altar between waves and by day.");
				} else if (fighting && hs.wave <= 1 && !(g_guide & 4)) {
					card(2, "THE NIGHT", "At dusk the dead rise in waves. The counter at the top shows how many are left in this wave. Clear every wave and dawn breaks. Fall, and the wave begins again - and your perks are lost.");
				} else if (fighting && hs.wave >= 2 && !(g_guide & 8)) {
					card(3, "BETWEEN WAVES", "A few seconds' breath before the next wave rises: heal, reload, find better ground, or run for an altar. The last few of every wave come straight for you.");
				} else if (!fighting && hs.round >= 1 && (g_guide & 4) && !(g_guide & 16)) {
					card(4, "DAWN", "The dead crumble at first light. Spend your Cursed Essence, then rest until dusk - every night is harder than the last.");
				}
			}
		}
		// (Noah: no movement-blocking hits) the night's dead never stagger you: the Steady perk (Mod Incoming Stagger x0)
		if (auto* steady = dh->LookupForm<RE::BGSPerk>(gen::kSteadyPerk, gen::kPlugin); steady && !p->HasPerk(steady)) {
			p->AddPerk(steady);
			logger::info("classes: Steady given - the night's dead never stagger you");
		}
		{  // (Noah: "increase the attack speed with melee weapons") both hands' swing speed, from the Mod Configuration menu
			// (Noah: "a bow and crossbow draw speed changer next to the melee speed") Skyrim's weapon speed scales a bow's
			// draw and a crossbow's reload as it does a swing: with a bow or crossbow in hand it takes the draw setting
			auto*       av = p->AsActorValueOwner();
			auto*       held = p->GetEquippedObject(false);
			auto*       wp = held ? held->As<RE::TESObjectWEAP>() : nullptr;
			const bool  ranged = IsRangerWeapon(wp);
			const float want = ranged ? Settings::DrawSpeed() : Settings::MeleeSpeed() * (Movement::PowerSwing() ? 1.0f : gen::kLightSwing);   // (Noah's BO3 movement: light swings 1.2x)
			if (std::abs(av->GetBaseActorValue(RE::ActorValue::kWeaponSpeedMult) - want) > 0.01f) av->SetBaseActorValue(RE::ActorValue::kWeaponSpeedMult, want);
			if (std::abs(av->GetBaseActorValue(RE::ActorValue::kLeftWeaponSpeedMultiply) - want) > 0.01f) av->SetBaseActorValue(RE::ActorValue::kLeftWeaponSpeedMultiply, want);
		}  // (Noah: still there before the class was chosen - from the first moment now)
		DressUnder();  // (Noah: a bra and underwear, never bare - in the inventory too; the equip event dresses you the moment the robe comes off)
		{
			auto line = WonderLineNow();
			auto prog = ProgressNow();
			CodexSnap snap;
			snap.cls = g_class.load();
			snap.freed = FreedCount();
			snap.points = Points::Get();
			snap.nights = static_cast<int>(Save::Get(gen::kAV_round));
			snap.wonder = line;
			if (snap.cls >= 0) {
				Hud::State tmp;
				Kit::Fill(tmp);
				for (const auto& k : tmp.kitLines) snap.kit.push_back({ k.name, k.info, k.tier, k.asc, k.cost, k.can, k.carried, k.color });
			}
			std::scoped_lock l(g_lineLock);
			g_line = std::move(line);
			g_progress = std::move(prog);
			g_progressCls = g_class.load();
			g_codexSnap = std::move(snap);
		}
		// (Fletcher's Sap Draught: the quiver's regrowth comes sooner and faster - Bows.inl TickRegen)
		// (Noah: "remove the indrik mounts mod, since we have our dragon glider for movement") no mounts for the Summoner
		// (Noah: "summoner should start with 2 summon slots and go up for every 2 echo altars freed - max 7")
		int cap = 1;
		if (g_class.load() == coffer::kSummoner) {
			// (Noah: "make the max minions 4, which include the starting 2 slots, the perk that increases it by 1 slot, and the
			// summoner armor upgrade") 2, the Mead one more, the robes' Tier II one more - no more from freed cities
			// (Noah, Dec 23: "+1 summon slot per upgrade starting at 1 base and max being 4 legendary and the perk can make it 5 total") the
			// Necromancer Set's tier gives them, Pack Leader Mead one more
			cap = NecroSlots();
		}
		for (int n = 2; n <= 8; ++n) {
			auto* perk = dh->LookupForm<RE::BGSPerk>(gen::kSummonCapPerks[n - 2], gen::kPlugin);
			if (!perk) continue;
			const bool want = n == cap, have = p->HasPerk(perk);
			if (want && !have) {
				p->AddPerk(perk);
				Hud::Banner("Summon slots: " + std::to_string(n), 3.0f);
				logger::info("classes: summon cap {}", n);
			} else if (!want && have) {
				p->RemovePerk(perk);
			}
		}
	}

	// (the Spellsword's and the Ranger's altar gear) a weapon of the class's mods, its material by how many cities are
	// freed: Steel and Orcish at first, Dwarven and Elven with one, Glass, Ebony and the Dwemer's best with two, Daedric,
	// Dragonbone and the named blades with three
	int MaterialTier(std::string_view a_name)
	{
		static constexpr std::pair<std::string_view, int> kTiers[] = { { "Daedric", 3 }, { "Dragon", 3 }, { "Daedra", 3 }, { "Stahlrim", 3 }, { "Cataclysm", 3 }, { "Moonlight", 3 },
			{ "Giant Crusher", 3 }, { "Spirit Sword", 3 }, { "Deathbane", 6 }, { "Mirror", 6 }, { "Shadow Blade", 6 }, { "Hex", 6 },  // (the classes' growth: the Spellsword's Legendary steel, at six freed altars)
			 { "Glass", 2 }, { "Ebony", 2 }, { "Advanced", 2 }, { "Nordic", 2 }, { "Slayer", 2 }, { "Ballista", 2 },
			{ "Dwarven", 1 }, { "Dwemer", 1 }, { "Elven", 1 }, { "Silver", 1 }, { "Imperial", 1 }, { "Falmer", 1 }, { "Repeater", 1 }, { "Tribow", 1 }, { "Twin", 1 } };
		for (auto [k, t] : kTiers) if (a_name.find(k) != std::string_view::npos) return t;
		return 0;
	}
	// (Noah: "unique two-handed weapons in the Echo Altar for the Spellsword, with enchantments") Skyrim's named
	// greatswords, battleaxes and warhammers, each at its own number of freed altars; the Ebony Blade is Legendary
	struct Unique { std::string_view plugin; RE::FormID id; int tier; };
	constexpr Unique kTwoHanders[] = {
		{ "Skyrim.esm", 0x06AF63, 0 },      // Trollsbane
		{ "Skyrim.esm", 0x01C4E6, 1 },      // the Rueful Axe
		{ "Dawnguard.esm", 0x011BAD, 2 },   // the Dawnguard Rune Hammer
		{ "Spellsword.esp", 0x00C0C5, 2 },  // Greatsword of the Righteous
		{ "Dragonborn.esm", 0x01AEA4, 3 },  // the Bloodskal Blade
		{ "Skyrim.esm", 0x02ACD2, 3 },      // Volendrung
		{ "Spellsword.esp", 0x01910A, 4 },  // the Aetherial Great Spellsword
		{ "Skyrim.esm", 0x04A38F, 6 },      // the Ebony Blade
	};
	int GearTier(const RE::TESBoundObject* a_obj)
	{
		if (!a_obj) return 0;
		for (const auto& u : kTwoHanders) {
			if (a_obj->GetLocalFormID() == u.id && a_obj->GetFile(0) && a_obj->GetFile(0)->GetFilename() == u.plugin) return u.tier;
		}
		return a_obj->GetName() ? MaterialTier(a_obj->GetName()) : 0;
	}
	int AltarGearUpgrades(const RE::TESForm* a_w)
	{
		// (the class audit: the Dragon Slayer, the Spellsword's wonder, never grew - four times weaker than its Madness Sword)
		// it stands two tiers above your blade (Tier III at the least), three once the three dragons fall
		if (auto* sl = Slayer(); a_w && sl && a_w == sl) return AfterSovngarde() ? kWonderUps + 1 : kWonderUps;  // (Noah: the wonders the strongest of their class - above the blade's highest tier, 13)
		if (const int kt = Kit::TierOfWeapon(a_w); kt >= 0) return kt;  // (the altar rework: a kit or relic blade's own tiers)
		auto* b = a_w ? a_w->As<RE::TESBoundObject>() : nullptr;
		if (!b || !b->GetFile(0)) return -1;
		bool altar = b->GetFile(0)->GetFilename() == "Spellsword.esp";
		for (const auto& u : kTwoHanders) altar |= b->GetLocalFormID() == u.id && b->GetFile(0)->GetFilename() == u.plugin;
		return altar ? std::clamp(GearTier(b), 0, 3) : -1;
	}
	// one light blow of a blade: its share of one of the night's dead (before the night's power) - the one upgrade curve on its
	// tiers. (Noah: "the sword slashes ... should do the same damage as the swords light attack that grows through the tiers")
	// (Noah, Dec 6: "One damage scale" - "same 'light 2, heavy 1' on the night each unlocks", for every weapon, flask and spell) the night
	// a tier opens (Kit::NightGate: I night 3, II 7, III 12, Ascend 18 then one every 6) and how far behind tonight's dead it has fallen
	// since: the dead's health then over now, to the 0.6 (gently), held between 0.3 and 1.6
	float TierPace(int a_tier)
	{
		const int   kt = std::max(0, a_tier);
		const int   gate = Kit::NightGate(std::min(kt, 4)) + 6 * std::max(0, kt - 4);
		const float now = Director::RoundHealth(), atGate = Director::HealthOnNight(std::max(1, gate));
		return std::clamp(now > 1.0f && atGate > 1.0f ? std::pow(atGate / now, 0.6f) : 1.0f, 0.3f, 1.6f);
	}
	float BladeShare(const RE::TESObjectWEAP* a_w)
	{
		if (Tablet::IsTablet(a_w)) return Tablet::Share();   // (the Tablet's donated weapons: one or two tiers over your sword, nothing else)
		const int gear = AltarGearUpgrades(a_w);
		float share = gen::kShareMelee * (gear >= 0 ? UpgradeMult(gear) : 1.0f);
		// (Noah, Dec 6: "the class weapons and tier upgrades should all scale so its balanced ... maybe we need to do a full game balance" -
		// his picks: the full pass; "Light 2, heavy 1" for a tier just opened) a class weapon's blow is sized to the night its tier opens: on
		// that night a light blow takes about half of one of the dead (with Skyrim's own hit on top), a heavy one all of it; as the nights
		// go on and the dead grow tougher it falls behind - gently (the dead's health to the 0.6) - until the next tier puts it back
		if (const int kt = Kit::TierOfWeapon(a_w); kt >= 0 && !Tablet::IsTablet(a_w)) {
			share = 0.6f * TierPace(kt);   // (with the night's power (x0.85 on night 1 to x1.15+ later) just over half: two light blows kill on the night the tier opens)
		}
		// (the class audit: the Spellsword's blade, single-target, trailed every other class) its blade a half again; a
		// two-handed wonder's slower swing made up for
		if (Get() == 3 && a_w && a_w == SpellswordBlade()) share *= 1.35f;   // (the Doomcaller's greatsword: a slower swing made up for)
		else if (Get() == 3 && gear >= 0 && a_w && a_w->IsTwoHandedSword()) share *= 1.6f;
		return share;
	}








	bool WonderOpen()   // any path's secret under way (every class may win every wonder)
	{
		for (int c = 0; c < 4; ++c) if (g_wStep[c] >= 1 && g_wStep[c] <= kWonderSteps) return true;
		return false;
	}
	// (Noah: "the sound effect that the grey beards use to call the dragon born should play when the Easter egg for the class
	// wonder weapon is completed ... They should be retrieved at the reliquary in high hrothgar") a path's secret won: the
	// Greybeards' "Dovahkiin!" rolls over Skyrim, and the wonder waits on its pedestal in the Reliquary
	void GreybeardsCall()
	{
		auto* am = RE::BSAudioManager::GetSingleton();
		for (const RE::FormID id : { 0x0C3CABu, 0x10F85Eu }) {  // Skyrim.esm: QSTGreybeardCall's and QSTGreybeardRumble's sounds (MQ104: the Greybeards summon you)
			auto* d = RE::TESForm::LookupByID<RE::BGSSoundDescriptorForm>(id);
			RE::BSSoundHandle h;
			if (d && am && am->GetSoundHandle(h, static_cast<RE::BSISoundDescriptor*>(d))) {
				h.SetVolume(1.0f);
				h.Play();
			}
		}
		if (auto* p = RE::PlayerCharacter::GetSingleton(); p && Settings::ScreenShake()) RE::ShakeCamera(0.5f, p->GetPosition(), 2.5f);
	}
	void EarnWonder(int a_cls)
	{
		if (a_cls < 0 || a_cls >= 4 || g_wStep[a_cls] >= kWonderTaken) return;
		g_wStep[a_cls] = kWonderWaiting;
		GreybeardsCall();
		Stats::Note(Stats::kWonder);
		Points::Add(3000);
		Tasks::Later(2.5f, [a_cls] {
			Hud::Lore("DOVAHKIIN! THE GREYBEARDS CALL",
				fmt::format("A secret is won. The Greybeards' Voice rolls across Skyrim: the {} waits for you, floating in the great hall of High Hrothgar.", kWonderName[a_cls]),
				14.0f);
		});
		logger::info("classes: wonder {} won - it waits in the Reliquary", kWonderName[a_cls]);
	}
	// (Noah: "my kit didn't include philosophers flask or the staff of magnus") the test kit's two item wonders, quietly, and
	// the Reliquary shows them taken
	void KitWonders()
	{
		auto* p = RE::PlayerCharacter::GetSingleton();
		if (!p) return;
		if (auto* m = Javelin(); m && p->GetItemCount(m) <= 0) GiveItem(p, m, 1, false);
		GiveFlask(6);
		if (auto* sc = Soulcaller(); sc && p->GetItemCount(sc) <= 0) GiveItem(p, sc, 1, false);   // (the Summoner's: the Soulcaller's Staff)
		for (int c = 0; c < 4; ++c) g_wStep[c] = kWonderTaken;   // (every class's wonder: the Dragon Slayer is given beside the kit)
		logger::info("testkit: the four wonders - Bonelord's Greatblade, the Spectral Javelin, the Catalyst Wand, the Dragon Slayer");
	}
	void DevGiveWonder(int a_cls)
	{
		if (a_cls < 0 || a_cls >= 4) return;
		GrantWonder(a_cls);
		auto* p = RE::PlayerCharacter::GetSingleton();
		auto* em = RE::ActorEquipManager::GetSingleton();
		auto* dh = RE::TESDataHandler::GetSingleton();
		RE::TESBoundObject* w = a_cls == coffer::kDestruction ? static_cast<RE::TESBoundObject*>(Javelin()) : a_cls == coffer::kSpellsword ? static_cast<RE::TESBoundObject*>(Slayer())
		                      : nullptr;
		(void)dh;
		if (p && em && w) em->EquipObject(p, w);
		logger::info("dev: wonder {} given", kWonderName[a_cls]);
	}
	void DevWonder(int a_cls, int a_st)
	{
		if (a_cls < 0 || a_cls >= 4) return;
		if (a_st == kWonderWaiting) {
			g_wStep[a_cls] = 0;
			EarnWonder(a_cls);
		} else {
			g_wStep[a_cls] = static_cast<std::uint8_t>(std::clamp(a_st, 0, 5));
		}
		logger::info("dev: wonder {} state {}", kWonderName[a_cls], g_wStep[a_cls]);
	}
	int  WonderState(int a_cls) { return a_cls >= 0 && a_cls < 4 ? g_wStep[a_cls] : 0; }
	std::string_view WonderName(int a_cls) { return a_cls >= 0 && a_cls < 4 ? kWonderName[a_cls] : ""; }
	int  WonderMask()
	{
		int m = 0;
		for (int c = 0; c < 4; ++c) m |= g_wStep[c] >= kWonderTaken ? 1 << c : 0;
		return m;
	}
	bool TakeWonder(int a_cls)
	{
		if (a_cls < 0 || a_cls >= 4) return false;
		auto* p = RE::PlayerCharacter::GetSingleton();
		if (g_wStep[a_cls] == kWonderWaiting) {
			GrantWonder(a_cls);
			return true;
		}
		if (g_wStep[a_cls] == kWonderTaken && p) {  // (lost from the pack, or a new copy wanted: given again)
			const bool have = a_cls == coffer::kSummoner ? (Soulcaller() && p->GetItemCount(Soulcaller()) > 0) : a_cls == coffer::kDestruction ? (Javelin() && p->GetItemCount(Javelin()) > 0)
			                : a_cls == coffer::kAlchemist ? (FlaskItem(6) && p->GetItemCount(FlaskItem(6)) > 0) : (Slayer() && p->GetItemCount(Slayer()) > 0);
			if (!have) {
				// (the audit: a dropped bow or blade was given again for free - copies without end) a lost weapon is made
				// again for 5,000 Cursed Essence; the spells cost nothing (they can't be copied)
				const bool weapon = a_cls == coffer::kDestruction || a_cls == coffer::kSpellsword;
				if (weapon && !Points::Spend(5000)) {
					Hud::Banner(std::string(kWonderName[a_cls]) + " is out in the world. Its pedestal makes it again for 5,000 Cursed Essence.", 5.0f);
					return true;
				}
				GrantWonder(a_cls);
				return true;
			}
		}
		return false;
	}
	// (Noah, 2026-11-21: "When I pickup the wonders from their pedestals they should disappear from the pedestal ... with the ability to
	// place them back for other players to use as well as to start the final quest") the wonder's own thing in the pack
	RE::TESBoundObject* WonderItem(int a_cls)
	{
		switch (a_cls) {
		case coffer::kSummoner: return Soulcaller();
		case coffer::kDestruction: return Javelin();
		case coffer::kAlchemist: return FlaskItem(6);
		case coffer::kSpellsword: return Slayer();
		}
		return nullptr;
	}
	bool CarriesWonder(int a_cls)
	{
		auto* p = RE::PlayerCharacter::GetSingleton();
		auto* it = WonderItem(a_cls);
		return p && it && p->GetItemCount(it) > 0;
	}
	// a friend's wonder standing in our Reliquary, taken up: the thing itself, its quest still theirs
	void LendWonder(int a_cls)
	{
		if (a_cls >= 0 && a_cls < 4) GrantWonder(a_cls, false);
	}
	// set back on its pedestal: every copy out of the pack (unequipped first); one of ours waits there again
	bool PutBackWonder(int a_cls)
	{
		auto* p = RE::PlayerCharacter::GetSingleton();
		auto* it = WonderItem(a_cls);
		if (!p || !it || a_cls < 0 || a_cls >= 4) return false;
		const int n = p->GetItemCount(it);
		if (n <= 0) return false;
		auto* em = RE::ActorEquipManager::GetSingleton();
		for (bool left : { false, true }) {
			if (em && p->GetEquippedObject(left) == it) em->UnequipObject(p, it, nullptr, 1, nullptr, false, false, false, true);
		}
		p->RemoveItem(it, n, RE::ITEM_REMOVE_REASON::kRemove, nullptr, nullptr);
		if (g_wStep[a_cls] == kWonderTaken) g_wStep[a_cls] = kWonderWaiting;
		Forms::Play(gen::Sound::ward_lit);
		logger::info("classes: {} set back on its pedestal", kWonderName[a_cls]);
		return true;
	}
	bool WonderEarned()
	{
		for (auto s : g_wStep) if (s >= kWonderTaken) return true;
		return false;
	}
	CodexSnap Codex()
	{
		std::scoped_lock l(g_lineLock);
		return g_codexSnap;
	}
	std::vector<std::string> Progress(int& a_cls)
	{
		std::scoped_lock l(g_lineLock);
		a_cls = g_progressCls;
		return g_progress;
	}
	std::string WonderLine()
	{
		std::scoped_lock l(g_lineLock);
		return g_line;
	}
	std::string WonderLineNow()
	{
		// the wonder you're after: your own class's while it isn't yours, then whichever is next
		int c = g_class.load();
		if (c < 0) return {};
		for (int k = 0; k < 4; ++k) if (g_wStep[k] == kWonderWaiting) return std::string(kWonderName[k]) + " waits in High Hrothgar's great hall";
		if (g_wStep[c] >= kWonderTaken) {
			c = -1;
			for (int k = 0; k < 4 && c < 0; ++k) if (g_wStep[k] < kWonderTaken) c = k;
			if (c < 0) return "All four wonders are yours";
		}
		const int st = g_wStep[c];
		if (st == kWonderWaiting) return std::string(kWonderName[c]) + " waits in High Hrothgar's great hall";
		if (st > kWonderSteps) return std::string(kWonderName[c]) + " is yours";
		if (st == 0) return fmt::format("{}: free {} more {} to wake your path's secret", kWonderName[c], std::max(0, kWonderOpensAt - FreedCount()), kWonderOpensAt - FreedCount() == 1 ? "city" : "cities");
		return std::string(kWonderName[c]) + ": " + Eggs::Line();
	}

	// ---- (Noah: Destruction's new wonder, "Staff of Magnus: a held beam that drains the dead and erupts at the end, plus a
	// charged shot that leaves a sun-like orb pulsing damage") Skyrim's own Staff of Magnus and its beam: each touch of the
	// beam drains the dead it holds and feeds your magicka; when the beam lets go it erupts where it last held - held two
	// seconds or more, the eruption leaves an orb of searing light pulsing on everything round it for five seconds ----
	namespace
	{
		struct MagnusState { RE::NiPoint3 at; float held = 0, since = 99.0f; bool on = false; std::chrono::steady_clock::time_point last{}; };
		MagnusState g_magnus;
		struct MagnusOrb { RE::NiPoint3 at; float left = 5.0f, tick = 0; };
		std::vector<MagnusOrb> g_orbs;
		float MagnusTop() { return UpgradeMult(AfterSovngarde() ? kWonderUps + 1 : kWonderUps) * (0.7f + 0.3f * Arcana::Power()); }
		void MagnusHit(RE::PlayerCharacter* p, RE::Actor* a_target)
		{
			const auto now = std::chrono::steady_clock::now();
			if (now - g_magnus.last < std::chrono::milliseconds(200)) { g_magnus.at = a_target->GetPosition(), g_magnus.since = 0; return; }
			g_magnus.last = now;
			g_magnus.at = a_target->GetPosition(), g_magnus.since = 0, g_magnus.on = true;
			Gun::AreaHurt(a_target->GetPosition() + RE::NiPoint3{ 0, 0, 40.0f }, 110.0f, 0.16f * MagnusTop(), "");
			auto* av = p->AsActorValueOwner();
			av->RestoreActorValue(RE::ActorValue::kMagicka, av->GetPermanentActorValue(RE::ActorValue::kMagicka) * 0.02f);
		}
		void TickMagnus(float a_delta)
		{
			auto* p = RE::PlayerCharacter::GetSingleton();
			auto* mg = Magnus();
			// (Noah, 2026-11-21: "you can obtain the staff of Magnus in base Skyrim") no longer a wonder: Skyrim's staff is Skyrim's
			if (constexpr bool kMagnusWonder = false; !kMagnusWonder) return;
			if (!p || !mg) return;
			// its charge never runs down (the class's wonder, not a soul-gem staff)
			for (const bool left : { false, true }) if (p->GetEquippedObject(left) == mg) p->AsActorValueOwner()->RestoreActorValue(left ? RE::ActorValue::kLeftItemCharge : RE::ActorValue::kRightItemCharge, 1.0e6f);
			if (g_magnus.on) {
				g_magnus.since += a_delta;
				if (g_magnus.since < 0.45f) {
					g_magnus.held += a_delta;
				} else {  // the beam let go: it erupts where it last held
					const bool charged = g_magnus.held >= 2.0f;
					const float top = MagnusTop();
					Gun::ElemBurst(4, g_magnus.at, charged ? 2.6f : 1.4f, 0.0f, 1.0f);
					Gun::Motes(4, g_magnus.at, charged ? 2.2f : 1.3f, charged ? 3.0f : 2.0f);  // (Noah: fine motes off the ground where it struck)
					Gun::ElemBurst(2, g_magnus.at + RE::NiPoint3{ 0, 0, 30.0f }, charged ? 1.8f : 1.0f, 0.08f, 0.8f);
					Gun::FxBlast(charged ? "shockmass" : "runeshock", g_magnus.at);
					Gun::AreaHurt(g_magnus.at, charged ? 380.0f : 230.0f, (charged ? 1.2f : 0.45f) * top, "");
					if (charged && g_orbs.size() < 4) g_orbs.push_back({ g_magnus.at + RE::NiPoint3{ 0, 0, 90.0f }, AfterSovngarde() ? 7.0f : 5.0f, 0.0f });
					g_magnus.on = false, g_magnus.held = 0;
				}
			}
			for (auto& o : g_orbs) {
				o.left -= a_delta;
				if ((o.tick -= a_delta) > 0) continue;
				o.tick = 0.5f;
				Gun::ElemBurst(4, o.at, 1.6f, 0.0f, 0.6f);
				Gun::AreaHurt(o.at - RE::NiPoint3{ 0, 0, 90.0f }, 320.0f, 0.25f * MagnusTop(), "");
			}
			std::erase_if(g_orbs, [](const MagnusOrb& o) { return o.left <= 0; });
		}
	}

	// ---- (Noah, 2026-11-21: Destruction's new wonder, "Spectral Javelin: Carved from a dragon's spine. Hold to charge it like a
	// bow draw; the longer the charge, the bigger the blast. A kill makes it ricochet to the next enemy before it returns" - and,
	// as every one of the spears offered, "switches element to match the fire, frost or shock spell in your other hand, and comes
	// back to your hand after a throw") Held: the attack drawn back overhand and held while it charges (full at 1.5 s, the
	// element's light gathering at the point); let go: thrown where you aim, flat and fast. Where it strikes it bursts in the
	// element of the spell in the other hand (fire if none) - the burst's size and harm grow with the charge. If the burst kills,
	// it flies on to the nearest of the dead it hasn't struck (one more, up to three at full charge, each a little weaker), then
	// home to your hand through anything in its way. Your hand is empty while it's away ----
	namespace
	{
		constexpr const char* kJavModel = "CurseOfAlduin\\wyrmspine\\wyrmspine.nif";
		struct Javelin_ { bool charging = false, away = false, left = false, pressed = false, flying = false; float charge = 0, away_t = 0, glow = 0; int el = 0, bounces = 0; float power = 0; std::vector<RE::FormID> struck; };
		Javelin_ g_jav;
		// (Noah, 2026-11-24: "I need to be able to see the projectile hit and when it bounces to other enemies") in flight it carries
		// its element streaming behind it - Skyrim's own bolt of that element (fxmap.ini CurseOfAlduin\wyrmspine\fly_*)
		const char* JavFlyModel(int a_el)
		{
			static constexpr const char* kFly[8] = { "CurseOfAlduin\\wyrmspine\\fly_fire.nif", "CurseOfAlduin\\wyrmspine\\fly_frost.nif", "CurseOfAlduin\\wyrmspine\\fly_shock.nif",
				"CurseOfAlduin\\wyrmspine\\fly_wind.nif", "CurseOfAlduin\\wyrmspine\\fly_sun.nif", "CurseOfAlduin\\wyrmspine\\fly_blood.nif", "CurseOfAlduin\\wyrmspine\\fly_void.nif",
				"CurseOfAlduin\\wyrmspine\\fly_poison.nif" };
			return kFly[std::clamp(a_el, 0, 7)];
		}
		float JavTop() { return UpgradeMult(AfterSovngarde() ? kWonderUps + 1 : kWonderUps) * (0.7f + 0.3f * Arcana::Power()); }
		// the spell in the other hand's element, as the bursts draw them (0 fire 1 frost 2 shock 3 wind 4 sun 5 blood 6 void 7 poison)
		int JavElement(bool a_left)
		{
			const int sp = Arcana::Hands()[a_left ? 1 : 0];
			if (sp < 0) return 0;
			switch (Arcana::ElementOf(sp)) {
			case coffer::kFrost: return 1;
			case coffer::kShock: return 2;
			case coffer::kPoison: case coffer::kCorrosion: return 7;
			case coffer::kSun: return 4;
			case coffer::kBlood: return 5;
			case coffer::kArcane: return 6;
			default: return 0;
			}
		}
		RE::NiPoint3 JavHand(RE::PlayerCharacter* a_p, bool a_left)
		{
			auto* cam = RE::PlayerCamera::GetSingleton();
			if (auto* root = a_p->Get3D(cam && cam->IsInFirstPerson())) {
				if (auto* hand = root->GetObjectByName(a_left ? "NPC L Hand [LHnd]" : "NPC R Hand [RHnd]")) {
					if (hand->world.translate.GetDistance(a_p->GetPosition()) < 250.0f) return hand->world.translate;
				}
			}
			return Gun::SwingFrom();
		}
		RE::NiPointer<RE::NiAVObject> g_javHeld[2];
		// (Noah, 2026-11-26: "When I throw the javelin, it should leave my hand until it returns") every copy of it on you - the
		// game's own (in the hand or on the back), the one we hold in the hand - unseen while it flies, seen again as it comes home
		void JavHide(RE::PlayerCharacter* a_p, bool a_hide)
		{
			for (const bool p1 : { false, true }) {
				auto* rt = a_p->Get3D(p1);
				if (auto* node = rt ? rt->GetObjectByName(g_jav.left ? "SHIELD" : "WEAPON") : nullptr) node->SetAppCulled(a_hide);
				if (auto& bip = a_p->GetBiped(p1)) {
					for (auto& o : bip->objects) if (o.item == Javelin() && o.partClone) o.partClone->SetAppCulled(a_hide);
				}
				if (auto& H = g_javHeld[p1 ? 1 : 0]) H->SetAppCulled(a_hide);
			}
		}
		void JavHome(const RE::NiPoint3& a_from);
		void JavBurst(const RE::NiPoint3& a_at, float a_c, bool a_first);
		constexpr float kJavReach = 3500.0f;   // (Noah, Dec 14, K2: 50 m - 70 units to the metre)
		void JavHome(const RE::NiPoint3& a_from);
		void JavFly(const RE::NiPoint3& a_from, RE::Actor* a_to, float a_c)
		{
			RE::NiPoint3 v = (a_to->GetPosition() + RE::NiPoint3{ 0, 0, 60.0f }) - a_from;
			const float d = v.Length();
			// (a bounce flies slowly enough to be followed by eye, its trail streaming)
			v = d > 1.0f ? v * (1500.0f / d) : RE::NiPoint3{ 0, 0, 1500.0f };
			Gun::Lob(JavFlyModel(g_jav.el), a_from, v, 1.0f, [a_c](const RE::NiPoint3& at) { JavBurst(at, a_c, false); }, 0.0f, 0.0f);
			Gun::LobReachLast(kJavReach, [](const RE::NiPoint3& at) { JavHome(at); });
			Gun::LobChaseLast(a_to);
			Gun::LobTrailLast([](const RE::NiPoint3& at, const RE::NiPoint3& v, float dt) { WeaponFx::Wake(at, v, dt); });
		}
		void JavBurst(const RE::NiPoint3& a_at, float a_c, bool a_first)
		{
			auto* p = RE::PlayerCharacter::GetSingleton();
			if (!p) return;
			const int el = g_jav.el;
			const float c = std::clamp(a_c, 0.0f, 1.0f);
			const float radius = 170.0f + 280.0f * c, share = (0.45f + 1.35f * c) * JavTop();
			// (Noah, Dec 14, C11: "a very light-blue spectral burst" - it was a cluster of random effects) one pale ice-blue spectral burst,
			// sized to the charge (fxmap jav_spectral_burst), and the frost blast's sound
			static constexpr const char* kSnd[8] = { "fireball", "frost", "runeshock", "fireball", "light", "bloodplague", "fireball", "poisongas" };
			(void)el;
			// (Noah, Dec 14, 23:03: "kind of blurry and it needs to look cooler as a wonder weapon" - his pick "Spectral shatter") a sharp
			// crack of light, fine shards and sparks, a thin shock ring to the burst's edge, ghost wisps rising (src/WeaponFx.cpp Shatter)
			// (Dec 20, his test: the burst "looks terrible" - his pick "Altar-style motes") the Echo Altar's freeing particles in pale spectral
			// blue: a burst of fine motes from the point struck and a ring of sparkles rolling out over the ground (tools/altarfx.py reveal), sized
			// to the blast it hurts - the old frost burst and the shatter's cards gone
			// (Dec 21, 23:20, approved) ghosts torn loose, the ground split, stone and dust thrown: src/MageFx.inl JavelinStrike
			(void)kSnd;
			Tasks::Later(0.02f, [a_at, radius, c] { Gun::JavelinStrike(a_at, radius, c); });   // (after the harm: only those still standing are thrown)
			std::vector<RE::ActorHandle> caught;
			for (auto* f : NearFoes(a_at, radius, 24)) {
				caught.push_back(f->GetHandle());
				g_jav.struck.push_back(f->GetFormID());
				g_lastHit[f->GetFormID()] = Javelin() ? Javelin()->GetFormID() : 0;
				LaySlow(f, 5.0f);   // (Dec 20, his pick: the frost-blue burst chills - Slowed 5 s)
			}
			Gun::AreaHurt(a_at, radius, share, "");
			logger::info("javelin: burst {} at charge {:.2f} - radius {:.0f}, {} caught (bounce {})", el, c, radius, caught.size(), g_jav.bounces);
			// a kill sends it on: to the nearest of the dead it hasn't struck yet, within 20 m
			Tasks::Later(0.2f, [caught, a_at, c]() {
				auto* pl = RE::PlayerCharacter::GetSingleton();
				if (!pl) return;
				// (Noah, Dec 14, 23:08: "it should explode chain (if there are other zombies nearby) and return on impact with anything")
				// whatever it struck - one of the dead, a wall, the ground - it chains on to the nearest of the dead it hasn't struck
				// yet within 14 m, then comes home
				(void)caught;
				const int most = 1 + static_cast<int>(std::floor(g_jav.power * 2.0f + 0.01f));   // (one more; at full charge up to three)
				if (g_jav.bounces < most) {
					RE::Actor* next = nullptr;
					float best = 1000.0f;
					for (auto* f : NearFoes(a_at, 1000.0f, 32)) {
						if (std::find(g_jav.struck.begin(), g_jav.struck.end(), f->GetFormID()) != g_jav.struck.end()) continue;
						if (const float d = f->GetPosition().GetDistance(a_at); d < best) best = d, next = f;
					}
					if (next) {
						++g_jav.bounces;
						logger::info("javelin: a kill - on to the next of the dead ({:.0f} away)", best);
						JavFly(a_at + RE::NiPoint3{ 0, 0, 70.0f }, next, c * 0.8f);
						return;
					}
				}
				JavHome(a_at + RE::NiPoint3{ 0, 0, 70.0f });
			});
			(void)a_first;
		}
		void JavHome(const RE::NiPoint3& a_from)
		{
			auto* p = RE::PlayerCharacter::GetSingleton();
			if (!p) return;
			Gun::Lob(JavFlyModel(g_jav.el), a_from, RE::NiPoint3{ 0, 0, 600.0f }, 1.0f, [](const RE::NiPoint3&) {
				auto* pl = RE::PlayerCharacter::GetSingleton();
				if (!pl) return;
				g_jav.away = false, g_jav.flying = false;
				JavHide(pl, false);
				// (Noah, 2026-11-26: "when it returns to my character, it shouldn't leave the damaging impact animation. It should only
				// do that when it's bouncing from enemy to enemy") home quietly
				logger::info("javelin: back in your hand");
			}, 0.0f, 0.0f);
			Gun::LobHomeLast(p);
			// (Dec 16, his: "it needs to deal damage when flying back to the player think of it like thor's hammer as a spear") on its way home
			// it cuts every one of the dead it passes through - each once, a third of a zombie's health and more with the charge
			auto cut = std::make_shared<std::unordered_set<RE::FormID>>();
			const float share = (0.3f + 0.3f * std::clamp(g_jav.power, 0.0f, 1.0f)) * JavTop();
			auto met = std::make_shared<bool>(false);
			Gun::LobTrailLast([cut, share, met](const RE::NiPoint3& at, const RE::NiPoint3& v, float dt) {
				WeaponFx::Wake(at, v, dt);
				if (auto* me = RE::PlayerCharacter::GetSingleton(); me && !*met) {   // (Dec 24: the arm goes up and catches it)
					const float left = std::max(0.0f, at.GetDistance(JavHand(me, g_jav.left)) - 60.0f) / std::max(400.0f, v.Length());
					if (left < 0.15f) *met = true, Gun::JavelinCatch(g_jav.left, left);
				}
				for (auto* f : NearFoes(at, 110.0f, 12)) {
					if (!f || f->IsDead() || !cut->insert(f->GetFormID()).second) continue;
					g_lastHit[f->GetFormID()] = Javelin() ? Javelin()->GetFormID() : 0;
					Gun::HurtOne(f, share);
					LaySlow(f, 5.0f);   // (Dec 20)
					Gun::Knock(f, 0.6f);
					Gun::ElemBurst(1, f->GetPosition() + RE::NiPoint3{ 0, 0, 80.0f }, 0.6f, 0.0f, 0.8f);
				}
			});
		}
		void JavThrow()
		{
			auto* p = RE::PlayerCharacter::GetSingleton();
			auto* cam = RE::PlayerCamera::GetSingleton();
			if (!p || !cam || !cam->cameraRoot) { g_jav.away = false; return; }
			const auto& w = cam->cameraRoot->world;
			RE::NiPoint3 dir{ w.rotate.entry[0][1], w.rotate.entry[1][1], w.rotate.entry[2][1] };
			dir.Unitize();
			RE::NiPoint3 from = JavHand(p, g_jav.left) + dir * 25.0f;
			RE::NiPoint3 aim = (w.translate + dir * 2400.0f) - from;   // (from the hand at the crosshair's point ahead, in either view)
			if (aim.Length() > 1e-3f) aim.Unitize(); else aim = dir;
			const float c = g_jav.power;
			g_jav.flying = true;
			JavHide(p, true);
			Gun::Lob(JavFlyModel(g_jav.el), from, aim * (2300.0f + 700.0f * c) + RE::NiPoint3{ 0, 0, 60.0f }, 1.0f, [c](const RE::NiPoint3& at) { JavBurst(at, c, true); }, 0.0f, 260.0f);
			Gun::LobReachLast(kJavReach, [](const RE::NiPoint3& at) { logger::info("javelin: 50 m out with nothing struck - home"); JavHome(at); });
			Gun::LobTrailLast([](const RE::NiPoint3& at, const RE::NiPoint3& v, float dt) { WeaponFx::Wake(at, v, dt); });   // (his pick: "Yes, spectral trail")
			// (Noah's workshop pick: the javelin flies with nothing on it until it lands - no torn-air sound either; its picked throw sound plays)
			logger::info("javelin: thrown at charge {:.2f}, element {}", c, g_jav.el);
		}
		// (Noah, 2026-11-24: "The Destruction class's Javelin is invisible in my character's hands, but I can see it on my back") a
		// one-handed weapon is drawn only from the hip: its model names the back as its sheath (it is carried there), so the game
		// leaves it on the back when it is drawn. While it is drawn, a copy of it is held in the hand (in both bodies) and the one
		// on the back is hidden; put away, the copy goes and the back's is shown again. (If the game ever does put it in the hand
		// itself, nothing is added.)
		void JavHang(RE::PlayerCharacter* a_p)
		{
			if (g_jav.flying) return;   // (in flight: nothing of it in your hands or on your back - JavHide)
			const bool drawn = a_p->AsActorState()->IsWeaponDrawn();
			const bool left = a_p->GetEquippedObject(true) == Javelin() && a_p->GetEquippedObject(false) != Javelin();
			const char* hn = left ? "SHIELD" : "WEAPON";
			for (const bool fp : { false, true }) {
				auto& H = g_javHeld[fp ? 1 : 0];
				auto& bip = a_p->GetBiped(fp);
				RE::NiAVObject* clone = nullptr;
				bool inHand = false, ours = false;
				if (bip) for (const auto slot : { RE::BIPED_OBJECT::kOneHandSword, RE::BIPED_OBJECT::kOneHandDagger, RE::BIPED_OBJECT::kTwoHandMelee, RE::BIPED_OBJECT::kShield }) {
					auto& o = bip->objects[slot];
					if (o.item != Javelin() || !o.partClone) continue;
					clone = o.partClone.get(), ours = true;
					for (auto* q = clone->parent; q; q = q->parent) if (std::string_view(q->name.c_str()) == hn) inHand = true;
					break;
				}
				auto* root = a_p->Get3D(fp);
				auto* node = root ? root->GetObjectByName(hn) : nullptr;
				auto* hand = node ? node->AsNode() : nullptr;
				const bool want = ours && drawn && !inHand && hand;
				if (want) {
					if (!H) H = Gun::LoadModel(kJavModel);
					if (H && H->parent != hand) {
						if (H->parent) H->parent->DetachChild2(H.get());
						hand->AttachChild(H.get(), true);
						H->local = RE::NiTransform{};
						RE::NiUpdateData ud;
						H->Update(ud);
						logger::info("javelin: held in the {} hand ({} body) - the back's copy hidden", left ? "left" : "right", fp ? "first-person" : "third-person");
					}
					if (clone && !clone->GetAppCulled()) clone->SetAppCulled(true);
				} else {
					if (H && H->parent) H->parent->DetachChild2(H.get());
					if (clone && !inHand && clone->GetAppCulled()) clone->SetAppCulled(false);
				}
			}
		}
		void TickJavelin(float a_delta)
		{
			auto* p = RE::PlayerCharacter::GetSingleton();
			if (!p) return;
			JavHang(p);
			{   // (his Sounds tab) held to charge: its hum; thrown: its flight; back in your hand: its return
				static bool wasAway = false, wasFly = false;
				const bool ch = g_jav.charging && !g_jav.away;
				if (ch && !Audio::Looping(7107)) Audio::LoopStart(7107, gen::Sound::sx_javelin_charge_loop, p), Audio::LoopVolume(7107, 0.6f);
				else if (!ch && Audio::Looping(7107)) Audio::LoopStop(7107, 200);
				const bool fl = g_jav.away && g_jav.flying;
				if (fl && !wasFly) Audio::Ui(gen::Sound::sx_javelin_flight_loop, 0.6f);
				if (!g_jav.away && wasAway && g_jav.away_t <= 12.0f) Audio::Ui(gen::Sound::sx_javelin_return, 0.7f);
				wasFly = fl, wasAway = g_jav.away;
			}
			if (g_jav.away) {
				g_jav.away_t += a_delta;
				if (g_jav.flying) JavHide(p, true);   // (out of the hand as it's let go - not while the arm still throws)
				if (g_jav.away_t > 12.0f) { g_jav.away = false, g_jav.flying = false; JavHide(p, false); logger::warn("javelin: lost in flight - back in your hand"); }
				return;
			}
			if (!g_jav.charging) return;
			if (!JavelinInHand(g_jav.left) || p->IsDead()) { g_jav.charging = false; return; }
			g_jav.charge = std::min(1.5f, g_jav.charge + a_delta);
			g_jav.el = JavElement(g_jav.left);
			// the element gathering at the point as it charges: brighter, then a flare when it's full
			if ((g_jav.glow -= a_delta) <= 0) {
				const float c = g_jav.charge / 1.5f;
				g_jav.glow = 0.28f;
				(void)c;   // (Nov 26 night: "Remove the charge element effect that sits above the players head")
			}
			static bool full = false;
			if (g_jav.charge >= 1.5f && !full) { full = true; Gun::BlastSound("runeshock", p->GetPosition(), 0.4f); }
			if (g_jav.charge < 1.5f) full = false;
		}
	}
	bool JavelinInHand(bool a_left)
	{
		auto* p = RE::PlayerCharacter::GetSingleton();
		auto* j = Javelin();
		return p && j && p->AsActorState()->IsWeaponDrawn() && p->GetEquippedObject(a_left) == j;
	}
	// (Noah, 2026-11-21: "I want light attack to be a close range jab attack and heavy attack would be the charged throw") a tap is
	// the rapier's thrust (its look's moveset, JavelinLook); held past a light attack's length the attack becomes the throw: the
	// held button is kept from Skyrim from then on (no power attack of its own starts), any jab still going is stopped, and the
	// arm draws back to charge
	// (Noah, 2026-11-24: "When I heavy attack, I shouldn't light attack and then charge the heavy ... if I quickly press the attack
	// button, it does the jab") the attack button is ours from the press: held past 0.22 s it draws the javelin back to charge (no
	// jab first); let go sooner and the jab plays then - Skyrim's own light attack (the rapier's thrust), started by us
	bool JavelinEats(bool a_left, const RE::ButtonEvent* a_b)
	{
		if (!a_b || !JavelinInHand(a_left)) return false;
		auto* p = RE::PlayerCharacter::GetSingleton();
		if (!p || p->IsDead()) return false;
		// (Noah, 2026-11-26: "I don't want to make it have a light attack. It should only be the throw") the press draws it back to
		// charge at once; let go and it flies - no jab
		if (a_b->IsDown()) {
			g_jav.pressed = !g_jav.away && !Gun::Throwing();
			if (g_jav.pressed && !g_jav.charging) {
				g_jav.charging = true, g_jav.left = a_left, g_jav.charge = 0, g_jav.glow = 0;
				g_jav.el = JavElement(a_left);
				Gun::JavelinDraw(a_left);
			}
			return true;
		}
		if (a_b->IsHeld() && !a_b->IsUp()) {
			if (g_jav.pressed && !g_jav.charging && !g_jav.away && !Gun::Throwing()) {
				g_jav.charging = true, g_jav.left = a_left, g_jav.charge = 0, g_jav.glow = 0;
				g_jav.el = JavElement(a_left);
				Gun::JavelinDraw(a_left);
			}
			return true;
		}
		if (a_b->IsUp()) {
			if (g_jav.charging) JavelinButton(a_left, false);
			g_jav.pressed = false;
			return true;
		}
		return true;
	}
	void JavelinLook()
	{
		auto* j = Javelin();
		auto* f = Lookup(0x019D0D, "NewArmoury.esp");   // Animated Armoury's Steel Rapier
		auto* s = f ? f->As<RE::TESObjectWEAP>() : nullptr;
		if (!j || !s) { logger::warn("javelin: no rapier to take the thrusts of - is Animated Armoury installed?"); return; }
		const std::string ownModel = j->GetModel() ? j->GetModel() : "";
		auto* const ownFirst = j->firstPersonModelObject;
		const auto ownSlot = j->GetEquipSlot();
		AdoptLook(j, s);
		if (!ownModel.empty()) j->SetModel(ownModel.c_str());
		if (ownFirst) j->firstPersonModelObject = ownFirst;
		if (ownSlot) j->SetEquipSlot(ownSlot);
		j->weaponData.reach = std::max(j->weaponData.reach, 1.3f);   // (a spear's length: a longer reach than the rapier's)
		// (Noah, Nov 27: "the javelin does the one hand sword put away animation but it shows up on my back" - "the jab should be
		// gone so only the throw", put away on the back properly) no rapier's moves left to use (the press only ever throws): it
		// is held and put away as a staff - one hand, drawn over the shoulder from the back, where its model hangs - so the other
		// hand keeps its spell for the throw's element
		j->weaponData.animationType = RE::WEAPON_TYPE::kStaff;
		logger::info("javelin: jabs as {} (reach {:.2f})", s->GetName(), j->weaponData.reach);
	}
	void JavelinButton(bool a_left, bool a_down)
	{
		auto* p = RE::PlayerCharacter::GetSingleton();
		if (!p || p->IsDead()) return;
		if (a_down) return;   // (a press is the jab's: Skyrim's own; the charge begins once it's held - JavelinEats)
		(void)a_left;
		if (!g_jav.charging) return;
		g_jav.charging = false, g_jav.pressed = false;
		g_jav.power = std::clamp(g_jav.charge / 1.5f, 0.0f, 1.0f);
		g_jav.away = true, g_jav.away_t = 0, g_jav.bounces = 0;
		g_jav.struck.clear();
		Gun::JavelinLoose([]() { JavThrow(); });
	}

	namespace { void MaceHit(RE::PlayerCharacter* a_p, RE::Actor* a_target, bool a_power); void DraugrHit(RE::Actor* a_target); void NightStrike(RE::Actor* a_f, float a_hit); void DoomKill(RE::TESForm* a_src); void ShoutKill(RE::Actor* a_dying); }
	bool LastBlow(RE::FormID a_foe, RE::FormID& a_src, bool& a_power, float a_within)
	{
		const auto it = g_blow.find(a_foe);
		if (it == g_blow.end() || std::chrono::duration<float>(std::chrono::steady_clock::now() - it->second.at).count() > a_within) return false;
		a_src = it->second.src, a_power = it->second.power;
		return true;
	}
	void SlayerHit(RE::Actor* a_t, bool a_power);   // (Dec 20, below)
	void NoteHit(RE::Actor* a_target, RE::FormID a_source, bool a_power)
	{
		auto* p = RE::PlayerCharacter::GetSingleton();
		if (!p || !a_target || a_target == p) return;
		if (g_lastHit.size() > 400) g_lastHit.clear(), g_powerHit.clear();
		auto* src = RE::TESForm::LookupByID(a_source);
		// (Noah: "melee kills with a spell in hand don't count") the blade's own spell strikes a moment after the blade: it must
		// not take the blade's place as the last thing to hit (the blade's time is kept on its own too)
		const bool blade = src && src->As<RE::TESObjectWEAP>() && !src->As<RE::TESObjectWEAP>()->IsBow() && !src->As<RE::TESObjectWEAP>()->IsCrossbow() && !src->As<RE::TESObjectWEAP>()->IsStaff();
		if (blade) g_lastBlade[a_target->GetFormID()] = std::chrono::steady_clock::now();
		if (g_lastBlade.size() > 400) g_lastBlade.clear();
		g_lastHit[a_target->GetFormID()] = a_source;
		g_blow[a_target->GetFormID()] = { a_source, a_power, std::chrono::steady_clock::now() };   // (Dec 19: the ragdoll's force by what killed it)
		if (g_blow.size() > 400) g_blow.clear();
		if (a_power) g_powerHit.insert(a_target->GetFormID()); else g_powerHit.erase(a_target->GetFormID());
		if (static int said = 0; said++ < 300) logger::info("hit: you struck {} with {} ({}, foe {})", a_target->GetName(), src ? src->GetName() : "?", a_power ? "power" : "light", Director::IsFoe(a_target));   // (Dec 8: every blow of yours logged)
		if (!Director::IsFoe(a_target) || a_target->IsDead()) return;
		if (!src) return;
		DraugrHit(a_target);   // (Draugr's Breath: the frozen shatter at the next blow)
		if (auto* nw = src->As<RE::TESObjectWEAP>(); nw && Get() == 3) NightStrike(a_target, BladeShare(nw) * (a_power ? 1.8f : 1.0f));   // (Dec 22, Nightfall: the first blow out of the dark)
		if (auto* sl = Slayer(); sl && src == sl) SlayerHit(a_target, a_power);   // (Dec 20: the Golden Fire on every blow; twice on dragons)
		MovesHit(a_target, src, a_power);   // (the class weapons' own Light moves on contact: Radiant Strike, Spellthrust)
		(void)&MutagenStrike;   // (Dec 10: the wonder is the Shadowflame Scythe - its moves on its swings, ClassMoves.inl ReaperSwing)
		if (auto* w = src->As<RE::TESObjectWEAP>(); w && !w->IsBow() && !w->IsCrossbow() && !w->IsStaff()) Perks::OnMeleeHit();  // (Bladesong Mead)
		(void)&MagnusHit;   // (the Staff of Magnus is Skyrim's own again: its beam's touch does only what Skyrim's does)
		// (Noah: "the old weapon abilities ... would be fully replaced") the class swords' and the Dragon Slayer's work is done by
		// their swings (MaceSwing, SlayerSwing)
		(void)a_power;
	}

	// (Noah: "I get the casting animation and the sound, but nothing is spawning") a summon spell cast: if no new
	// summon of yours stands within a moment and you are under your cap, the creature is called up here instead and
	// held for the spell's duration
	namespace
	{
		struct PendingSummon { RE::TESBoundObject* what = nullptr; float wait = 0, seconds = 60; int before = 0; std::string name; };
		std::vector<PendingSummon>                        g_pendingSummon;
		std::vector<std::pair<RE::ActorHandle, float>>    g_ownSummons;  // the ones called up here: seconds left
		RE::ActorHandle                                   g_boneDragon;  // (the Bone-Throne Horn's dragon)
		struct PendingThrall { RE::ActorHandle h; float wait; int level; };
		std::vector<PendingThrall>                        g_pendingThrall;  // struck by Reanimate: does it fall?
		std::vector<std::pair<RE::ActorHandle, float>>    g_thralls;        // the risen dead and the Riftblade's atronachs: seconds left
		std::mt19937                                      g_summonRng{ std::random_device{}() };
		std::unordered_set<RE::FormID>                    g_riftSummons;     // the Riftblade's atronachs (they hit by its tier)
		std::vector<RE::ActorHandle> g_summonMarks;  // (the Summoner's staff) the ones your summons are told to kill
		int CommandedNow(RE::PlayerCharacter* a_p)
		{
			int n = 0;
			for (auto& h : RE::ProcessLists::GetSingleton()->highActorHandles) {
				if (auto a = h.get(); a && a.get() != a_p && !a->IsDead() && !a->IsDisabled() && a->IsCommandedActor() && a->GetCommandingActor().get() == a_p) ++n;
			}
			return n;
		}
		int SummonCap(RE::PlayerCharacter* a_p)
		{
			auto* dh = RE::TESDataHandler::GetSingleton();
			for (int n = 8; n >= 2; --n) {
				if (auto* perk = dh ? dh->LookupForm<RE::BGSPerk>(gen::kSummonCapPerks[n - 2], gen::kPlugin) : nullptr; perk && a_p->HasPerk(perk)) return n;
			}
			return 1;
		}
		// a body of the night's dead (or a Flame Atronach) stood up on your side for a while: a teammate, out of the Curse's
		// faction, in yours; when its time is up it crumbles back into the dark
		static auto* PlayerFaction() { static auto* f = RE::TESForm::LookupByID<RE::TESFaction>(0x00000DB1); return f; }
#include "WyrmHorn.inl"
		bool IsBonelordUp(RE::Actor* a_a);   // (one of the Bone Colossi: up out of its own grave)
		bool IsNecroUp(RE::Actor* a_a);   // (NecroSummons.inl: one of the Necromancer's six)
		void EndThrall(RE::Actor* a)
		{
			if (!a) return;
			// (Noah: "My game crashed when I used the summoners wonder weapon ... crashed when they all started attacking" - it
			// went down 20 s on, the moment the eight wolves' time was up, each still wearing its ghostly shader and in a fight)
			// its shaders and effects stopped and its fight ended first; it is turned off now and deleted a moment later, once
			// the game has let go of it
			if (auto* pl = RE::ProcessLists::GetSingleton()) {
				pl->StopAllMagicEffects(*a);
				// (the deep review: the two later crashes came with the pack out too; a shader laid with ApplyEffectShader is no
				// magic effect - StopAllMagicEffects left the violet one running on a body about to be put away) ended here too
				pl->ForEachShaderEffect([a](RE::ShaderReferenceEffect* e) {
					if (e && e->target.get().get() == a) e->finished = true;
					return RE::BSContainer::ForEachResult::kContinue;
				});
				pl->ForEachModelEffect([a](RE::ModelReferenceEffect* e) {
					if (e && e->target.get().get() == a) e->finished = true;
					return RE::BSContainer::ForEachResult::kContinue;
				});
			}
			EndCombat(a);
			Gun::SummonGone(a->GetPosition());   // (Dec 23, his game: calling a fifth sent the oldest away in a red blast)
			Console(a, "SetPlayerTeammate 0");
			Director::PurgeLater(a);   // (Dec 6, the crashes: deleted only once the game has let it go)
		}
		RE::Actor* RaiseAlly(RE::PlayerCharacter* p, RE::TESNPC* a_base, const RE::NiPoint3& a_at, float a_seconds, float a_health, int a_cap)
		{
			if (!p || !a_base || !p->Is3DLoaded() || !p->GetParentCell()) return nullptr;
			std::erase_if(g_thralls, [](const auto& e) { auto a = e.first.get(); return !a || a->IsDisabled(); });
			while (static_cast<int>(g_thralls.size()) >= a_cap && !g_thralls.empty()) {  // (the oldest goes)
				EndThrall(g_thralls.front().first.get().get());
				g_thralls.erase(g_thralls.begin());
			}
			auto ref = p->PlaceObjectAtMe(a_base, false);
			auto* a = ref ? ref->As<RE::Actor>() : nullptr;
			if (!a) return nullptr;
			a->SetPosition(a_at, true);
			// (an ally belongs to you alone: every faction its kind is born in taken off - a wild wolf's pack, the Curse's dead -
			// so nothing in it can set it on you or on your other allies)
			for (const auto& fr : a_base->factions) if (fr.faction) a->RemoveFromFaction(fr.faction);
			if (auto* fac = Director::UndeadFactionForm()) a->RemoveFromFaction(fac);
			if (auto* pf = PlayerFaction()) a->AddToFaction(pf, 0);
			Console(a, "SetPlayerTeammate 1");
			if (a_health > 0) {
				auto* av = a->AsActorValueOwner();
				av->ModActorValue(RE::ACTOR_VALUE_MODIFIER::kPermanent, RE::ActorValue::kHealth, a_health - av->GetPermanentActorValue(RE::ActorValue::kHealth));
			}
			g_thralls.push_back({ a->GetHandle(), a_seconds });
			return a;
		}
		void TickThralls(RE::PlayerCharacter* p, float a_delta)
		{
			for (auto& pt : g_pendingThrall) {
				pt.wait -= a_delta;
				auto a = pt.h.get();
				if (!a) { pt.wait = 0; continue; }
				if (!a->IsDead()) continue;
				pt.wait = 0;
				// (the round 20 crash, Nov 26: a Bonereaper kill raised a Frost Brute, and the game fell 0.6 s later) a dead one placed
				// from a leveled or templated record wears a base made for it alone (a temporary FF form), freed with its body - an
				// ally placed from that base is left wearing freed memory. The record it was placed from, never the temporary one
				auto* base = a->GetActorBase();
				if (base && base->IsDynamicForm()) {
					base = nullptr;
					if (auto* lc = a->extraList.GetByType<RE::ExtraLeveledCreature>()) {
						for (auto* b : { lc->originalBase, lc->templateBase }) {
							if (auto* n = b ? b->As<RE::TESNPC>() : nullptr; n && !n->IsDynamicForm()) { base = n; break; }
						}
					}
					if (!base) {
						static int told = 0;
						if (told++ < 5) logger::info("classes: Reanimate - {} has only a temporary base, not raised", a->GetName());
						continue;
					}
				}
				// (Dec 18, the Necromancer's Raise the fallen: level -1 - 15 s, a zombie's own health, outside the summon cap)
				const bool risen = pt.level < 0;
				const float secs = risen ? 15.0f : 20.0f + 5.0f * static_cast<float>(pt.level);
				const float hp = Director::RoundHealth() * gen::kRounds.hpScale * (risen ? 1.0f : 1.5f + 1.0f * static_cast<float>(pt.level));
				const RE::NiPoint3 at = a->GetPosition();
				if (auto* t = RaiseAlly(p, base, at, secs, hp, risen ? 12 : pt.level >= 2 ? 3 : 2)) {
					if (risen) RisenLook(t, secs);
					if (risen) Gun::SummonGone(at); else Gun::FxBlast("dark", at + RE::NiPoint3{ 0, 0, 40.0f });
					a->Disable();  // (the body it rose from is gone)
					static int told = 0;
					if (told++ < 10) logger::info("classes: Reanimate - {} rises as your thrall for {:.0f} s", t->GetName(), secs);
				}
			}
			std::erase_if(g_pendingThrall, [](const PendingThrall& pt) { return pt.wait <= 0; });
			int ended = 0;   // (never a whole pack taken off in one frame: two at most, the rest the frames after)
			for (auto& [h, t] : g_thralls) {
				auto a = h.get();
				if (!a || a->IsDisabled()) { t = 0; continue; }
				t -= a_delta;
				if ((t <= 0 || a->IsDead()) && ended < 2) { EndThrall(a.get()); t = 0; ++ended; }
				else if (t <= 0) t = 0.001f;
			}
			std::erase_if(g_thralls, [](const auto& e) { return e.second <= 0; });
		}
		void TickSummons(float a_delta)
		{
			auto* p = RE::PlayerCharacter::GetSingleton();
			if (!p) return;
			TickThralls(p, a_delta);
			// (Noah: "the Summoner's conjurations should step out of Skyrim's conjuring portal" - as the Soulcaller's cats do) each
			// summon of yours, the moment it is first seen, has Skyrim's conjuring portal opened under it for 2 s
			if (static float portT = 0; (portT += a_delta) > 0.1f) {
				portT = 0;
				static std::unordered_set<RE::FormID> seen;
				if (seen.size() > 400) seen.clear();
				// (his Sounds tab) each family of summons arrives with its own sound; one going (its time out, or slain) its vanish
				static std::unordered_map<RE::FormID, std::pair<RE::ActorHandle, RE::NiPoint3>> out;
				for (auto it = out.begin(); it != out.end();) {
					auto a = it->second.first.get();
					if (!a || a->IsDead() || a->IsDisabled() || !a->IsCommandedActor()) { Audio::AtPoint(gen::Sound::sx_summon_vanish, it->second.second, 0.0f, 0.7f); it = out.erase(it); }
					else it->second.second = a->GetPosition(), ++it;
				}
				auto open = [](RE::Actor* a) {
					if (!a || a->IsDead() || a->IsDisabled() || !a->Is3DLoaded() || !seen.insert(a->GetFormID()).second) return;
					if (!IsNecroUp(a) && !IsBonelordUp(a)) Gun::QueueFx("CurseOfAlduin\\fx\\soul_portal.nif", a->GetPosition(), 1.1f, 0.0f, 2.0f, true);   // (Dec 21: the six came out of theirs already)
					std::string n = a->GetName() ? a->GetName() : "";
					for (auto& ch : n) ch = static_cast<char>(std::tolower(static_cast<unsigned char>(ch)));
					auto has = [&](const char* w) { return n.find(w) != std::string::npos; };
					using S = gen::Sound;
					const S s = has("atronach") ? S::sx_summon_atronachs : has("dremora") || has("daedr") ? S::sx_summon_daedra :
						has("dwarven") || has("dwemer") || has("spider") || has("sphere") || has("centurion") || has("ballista") ? S::sx_summon_dwemer :
						has("spriggan") ? S::sx_summon_wild : has("ash ") || has("husk") || has("ash spawn") ? S::sx_summon_ash :
						has("wolf") || has("bear") ? S::sx_summon_beasts : S::sx_summon_dead;
					if (!has("sabre")) Audio::At(s, a, 0.85f);   // (the Soulcaller's cat has its own, as it steps out)
					out[a->GetFormID()] = { a->GetHandle(), a->GetPosition() };
				};
				for (auto& h : RE::ProcessLists::GetSingleton()->highActorHandles) {
					if (auto a = h.get(); a && a.get() != p && a->IsCommandedActor() && a->GetCommandingActor().get() == p) open(a.get());
				}
				for (auto& [h, t] : g_ownSummons) if (auto a = h.get()) open(a.get());
			}
			// (the staff is gone: its bolt is no longer dressed each frame)
			for (auto& [h, t] : g_ownSummons) {
				auto a = h.get();
				if (!a || a->IsDisabled()) { t = 0; continue; }
				if ((t -= a_delta) <= 0 || a->IsDead()) {
					EndThrall(a.get());  // (no teammate the save remembers and can't find; put away a moment before it is deleted)
					t = 0;
				}
			}
			std::erase_if(g_ownSummons, [](const auto& e) { return e.second <= 0; });
			// (Noah: "a mini dragon that can fly around within 15 meters of the player and kill any enemies, with flying breath
			// attacks or fighting or shouts") the Bone-Throne's little dragon flies and fights as a dragon does; strayed past
			// 15 m it is drawn back toward you; and every 1.2 s it breathes green grave-fire down onto the nearest of the dead,
			// its stream seen from its jaws to where it lands - the strongest of any summon's
			// (Noah: the Horn of the Violet Wyrm - "burns enemies within 30 meters of the player") the horn's blow and rest, and
			// its wyrm (and at Legendary its wyrmling) flying and burning as below, held within 30 m of you
			TickHorn(a_delta);
			if (static float boneT = 0, breathTs[2] = { 0, 0.6f }; (boneT += a_delta) > 0.1f) {
				const float dt = boneT;
				boneT = 0;
				for (int wi = 0; wi < 2; ++wi) {
				float& breathT = breathTs[wi];
				breathT -= dt;
				if (auto a = g_wyrms[wi].get(); a && !a->IsDead() && !a->IsDisabled() && a->Is3DLoaded()) {
					const auto me = p->GetPosition();
					auto       at = a->GetPosition();
					RE::NiPoint3 flat = at - me;
					flat.z = 0;
					if (flat.Length() > 4500.0f && breathT < -4.0f) {  // (left far behind: at your side at once - not while it flies in)
						const float yaw = p->GetAngleZ() + 1.2f;
						a->SetPosition(me + RE::NiPoint3{ std::sin(yaw) * 400.0f, std::cos(yaw) * 400.0f, 250.0f }, true);
					} else if (flat.Length() > 3500.0f) {  // (Noah: "the leash on the dragon should be 50m") past it, drawn back toward you
						const RE::NiPoint3 want = me + flat * (3300.0f / flat.Length()) + RE::NiPoint3{ 0, 0, std::clamp(at.z - me.z, 80.0f, 600.0f) };
						RE::NiPoint3 step = want - at;
						if (const float d = step.Length(); d > 10.0f) a->SetPosition(at + step * std::min(1.0f, 220.0f * dt / d), true);  // (gently: a hard pull fought its flight)
					}
					if (auto t = a->GetActorRuntimeData().currentCombatTarget.get(); t && Director::PlayerSide(t.get(), p)) EndCombat(a);  // (never on you or a friend)
					// (Noah: "the dragon gets stuck in the air") hanging in one spot for 4 s (or more): it is carried round to a new
					// place on its circle about you and set on the nearest of the dead again, so its flight starts afresh
					{
						static RE::NiPoint3 lastAt[2]{};
						static float        stillT[2]{};
						if (at.GetDistance(lastAt[wi]) < 120.0f * dt) stillT[wi] += dt; else stillT[wi] = 0.0f;
						lastAt[wi] = at;
						if (stillT[wi] > 4.0f && at.z - me.z > 250.0f) {   // (up in the air: one standing on the ground to fight is left be)
							stillT[wi] = 0.0f;
							const float yaw = std::atan2(flat.x, flat.y) + 1.4f;
							a->SetPosition(me + RE::NiPoint3{ std::sin(yaw) * 1500.0f, std::cos(yaw) * 1500.0f, 700.0f }, true);
							EndCombat(a);
							if (const auto nf = NearFoes(me, 3500.0f, 1); !nf.empty()) SafeCombat(a.get(), nf[0]);
							logger::info("horn: the wyrm hung in the air 4 s - moved on round its circle");
						}
					}
					// (Noah: "cast green fire breath not ice breath") its own shouts held back (the frost, the drain, the
					// Soul Cairn's summons): its breath is the green grave-fire below
					if (auto* pr = a->GetActorRuntimeData().currentProcess; pr && pr->high) pr->high->voiceRecoveryTime = 1.0e6f;
					const auto foes = NearFoes(me, 3500.0f, 1);
					if (!foes.empty() && breathT <= 0) {
						breathT = 1.2f;
						SafeCombat(a.get(), foes[0]);
						at = a->GetPosition();
						const auto tgt = foes[0]->GetPosition();
						RE::NiPoint3 mouth = at + RE::NiPoint3{ 0, 0, 40.0f };
						if (auto* root = a->Get3D()) if (auto* head = root->GetObjectByName("NPC Head")) mouth = head->world.translate;
						const float pf = 0.7f + 0.3f * Arcana::Power();
						const float top = UpgradeMult(AfterSovngarde() ? kWonderUps + 1 : kWonderUps);
						// (Noah: "the dragon's breath needs to look like dragon flames from the actual dragon, not the particle
						// effects") Skyrim's own dragon fire breath (VoiceDragonFire01), breathed from its jaws at the foe
						static auto* breath = RE::TESForm::LookupByID<RE::SpellItem>(0x000252C2);
						// (Noah: "the dragon sound fx are also too loud") Skyrim's roaring breath only every third time (each 3.6 s) -
						// its burn on the dead still every 1.2 s
						static int breaths[2]{};
						if (auto* c = breath && breaths[wi]++ % 3 == 0 ? a->GetMagicCaster(RE::MagicSystem::CastingSource::kInstant) : nullptr) {
							a->SetHeading(std::atan2(tgt.x - at.x, tgt.y - at.y));
							c->CastSpellImmediate(breath, false, foes[0], 1.0f, false, 0.0f, a.get());
						}
						for (int k = 2; k <= 6; k += 2) Gun::AreaHurt(mouth + (tgt - mouth) * (k / 8.0f), 150.0f, 0.15f * top * pf, "");
						Gun::AreaHurt(tgt, 300.0f, 0.6f * top * pf, "");
					}
				}
			}
			}
			// (Noah: "they aren't attacking the Curse's enemies") every summon of yours not already fighting goes for the
			// nearest of the night's dead within reach
			if (static float look = 0; (look += a_delta) > 1.0f) {
				look = 0;
				std::vector<RE::Actor*> mine;
				for (auto& [h, t] : g_ownSummons) if (auto a = h.get()) mine.push_back(a.get());
				for (auto& [h, t] : g_thralls) if (auto a = h.get(); a && !a->IsDead()) mine.push_back(a.get());  // (the risen and the atronachs fight as summons)
				for (auto& h : RE::ProcessLists::GetSingleton()->highActorHandles) {
					if (auto a = h.get(); a && a.get() != p && !a->IsDead() && a->IsCommandedActor() && a->GetCommandingActor().get() == p) mine.push_back(a.get());
				}
				static std::unordered_set<RE::FormID> mighty;  // (Bonebinder's Brew) each summon made stronger once
				if (mighty.size() > 200) mighty.clear();
				static int diag = 0;
				if (!mine.empty() && diag++ % 5 == 0 && diag < 200) {  // (Noah: "my summons still weren't attacking") what each is doing
					for (auto* s : mine) {
						auto t = s->GetActorRuntimeData().currentCombatTarget.get();
						logger::info("summons: {} {:08X} - in combat {}, target {} {}", s->GetName(), s->GetFormID(), s->IsInCombat(), t ? t->GetName() : "none",
							t ? fmt::format("({:.0f} away, foe {})", t->GetPosition().GetDistance(s->GetPosition()), Director::IsFoe(t.get())) : std::string());
					}
				}
				static auto* playerFaction = RE::TESForm::LookupByID<RE::TESFaction>(0x00000DB1);
				std::vector<RE::NiPoint3> friends;  // (Noah, co-op: "your summons also guard your partner")
				if (Net::InLobby()) {
					for (auto& fh : RE::ProcessLists::GetSingleton()->highActorHandles) {
						if (auto f = fh.get(); f && !f->IsDead() && Party::IsFriend(f.get()) && f->GetPosition().GetDistance(p->GetPosition()) < 4000.0f) friends.push_back(f->GetPosition());
					}
				}
				for (auto* s : mine) {
					if (s->IsDead() || s->IsDisabled()) continue;
					// (Noah: "my summons start to kill me if I am damaging them") a stray blow of yours never turns one on you
					// or on a friend: it drops that fight at once
					if (auto t = s->GetActorRuntimeData().currentCombatTarget.get(); t && Director::PlayerSide(t.get(), p)) {
						EndCombat(s);
						static int told = 0;
						if (told++ < 10) logger::info("summons: {} turned on {} - called off", s->GetName(), t->GetName());
					}
					// (Noah: "my summons still weren't attacking the Curse's enemies, and the enemies weren't attacking them") on
					// the player's side by faction too: the night's dead (enemies of the player's faction) and it are foes
					if (playerFaction && !s->IsInFaction(playerFaction)) s->AddToFaction(playerFaction, 0);
					// (Noah: "the Spriggan summon made my screen super bright colors ... it kills all the enemies in a long area")
					// a summon keeps its bolts and blows: its auras, cloaks, swarms and mind spells (calm, frenzy, fear,
					// paralysis) and anything that tints the screen are taken from it once, when first seen
					static std::unordered_set<RE::FormID> tamed;
					if (tamed.size() > 400) tamed.clear();
					if (tamed.insert(s->GetFormID()).second) {
						auto wild = [](RE::SpellItem* sp) {
							if (!sp) return false;
							for (auto* e : sp->effects) {
								auto* m = e ? e->baseEffect : nullptr;
								if (!m) continue;
								using A = RE::EffectArchetypes::ArchetypeID;
								const auto k = m->GetArchetype();
								if (m->data.imageSpaceMod || k == A::kCloak || k == A::kCalm || k == A::kFrenzy || k == A::kDemoralize || k == A::kParalysis ||
									k == A::kInvisibility || e->GetArea() > 20 || (sp->GetSpellType() == RE::MagicSystem::SpellType::kAbility && m->IsHostile()))
									return true;
							}
							return false;
						};
						std::vector<RE::SpellItem*> drop;
						if (auto* base = s->GetActorBase(); base && base->actorEffects && base->actorEffects->spells) {
							for (std::uint32_t i = 0; i < base->actorEffects->numSpells; ++i) if (wild(base->actorEffects->spells[i])) drop.push_back(base->actorEffects->spells[i]);
						}
						for (auto* sp : s->GetActorRuntimeData().addedSpells) if (wild(sp)) drop.push_back(sp);
						for (auto* sp : drop) {
							s->RemoveSpell(sp);
							if (auto* mt = s->AsMagicTarget()) { RE::BSPointerHandle<RE::Actor> none; mt->DispelEffect(sp, none); }
						}
						if (!drop.empty()) logger::info("summons: {} - {} wild spell(s) taken (auras, swarms, mind spells)", s->GetName(), drop.size());
						// (Noah: "the Dremora and the Dwarven Spider are particularly strong") Skyrim's own weapon damage is
						// turned down as the dead's is: what a summon does to them is the share counted on its hit (src/Events.cpp)
						auto* sav0 = s->AsActorValueOwner();
						sav0->SetActorValue(RE::ActorValue::kAttackDamageMult, 1.0f);  // (Noah: "my summons don't do anything other than sponge damage" - their own blows at full against Skyrim's foes; the night's dead count the share)
						logger::info("summons: {} {:08X} ({:.0f} health) joined", s->GetName(), s->GetFormID(), sav0->GetPermanentActorValue(RE::ActorValue::kHealth));
					}
					// (Noah: "summons stay within 20 meters of the player at all times - they wander off and fight") past 20 m it
					// drops its fight and comes back to you; past 34 m it is brought to your side
					{
						const float pd = s->GetPosition().GetDistance(p->GetPosition());
						if (pd > 2400.0f || (pd > 1400.0f && !s->Is3DLoaded())) {
							if (!s->IsAIEnabled()) continue;  // (already on its way)
							const float yaw = p->GetAngleZ() + 2.4f;
							EndCombat(s);
							// (the stability audit: moved with its AI running - the pathing crash) asleep, set down, woken
							s->EnableAI(false);
							const auto to = p->GetPosition() + RE::NiPoint3{ std::sin(yaw) * 180.0f, std::cos(yaw) * 180.0f, 0.0f };
							Tasks::Later(0.05f, [h = s->GetHandle(), to] {
								auto a = h.get();
								if (!a || a->IsDead() || a->IsDeleted()) return;
								if (a->IsDisabled()) { a->EnableAI(true); return; }
								a->SetPosition(to, true);
								Tasks::Later(0.1f, [h] { if (auto b = h.get(); b && !b->IsDead() && !b->IsDisabled()) b->EnableAI(true); });
							});
							continue;
						}
						if (pd > 1400.0f) {
							EndCombat(s);
							s->EvaluatePackage(true, false);
							continue;
						}
						if (auto t = s->GetActorRuntimeData().currentCombatTarget.get(); t && t->GetPosition().GetDistance(p->GetPosition()) > 1500.0f &&
							std::none_of(friends.begin(), friends.end(), [&](const RE::NiPoint3& f) { return t->GetPosition().GetDistance(f) <= 1500.0f; })) {
							EndCombat(s);  // (its quarry ran past your 20 m: let it go)
						}
					}
					auto cur = s->GetActorRuntimeData().currentCombatTarget.get();
					// (Noah: "a staff that when attacks hit a target the summons focus that enemy until they're dead or a
					// different enemy is targeted") the marked one first
					RE::NiPointer<RE::Actor> m;
					{
						float md = 6000.0f;
						for (auto& mh : g_summonMarks) {
							auto c = mh.get();
							if (!c || c->IsDead() || c->IsDisabled() || !c->Is3DLoaded() || Director::Rising(c.get()) || c->GetPosition().GetDistance(p->GetPosition()) > 1450.0f) continue;
							if (c.get() == cur.get()) { m = c; break; }  // (already on one of them: it stays on it)
							if (const float d = c->GetPosition().GetDistance(s->GetPosition()); d < md) md = d, m = c;
						}
					}
					if (m) {
						if (cur.get() != m.get() && SummonMayEngage(s, m.get())) {
							SafeCombat(s, m.get());
						}
						continue;
					}
					if (cur && !cur->IsDead() && Director::IsFoe(cur.get())) continue;
					RE::Actor* best = nullptr;
					float bestD = 3000.0f;
					for (auto& h : RE::ProcessLists::GetSingleton()->highActorHandles) {
						auto z = h.get();
						if (!z || z->IsDead() || z->IsDisabled() || !z->Is3DLoaded() || !Director::IsFoe(z.get()) || Director::Rising(z.get())) continue;  // (not one still in the ground)
						if (z->GetPosition().GetDistance(p->GetPosition()) > 1400.0f &&
							std::none_of(friends.begin(), friends.end(), [&](const RE::NiPoint3& f) { return z->GetPosition().GetDistance(f) <= 1400.0f; })) continue;  // (only what comes within 20 m of you - or, co-op, of a friend: the Summoner's aura)
						if (z->IsCommandedActor() && z->GetCommandingActor().get() == p) continue;
						if (const float d = z->GetPosition().GetDistance(s->GetPosition()); d < bestD) bestD = d, best = z.get();
					}
					if (best && SummonMayEngage(s, best)) {
						SafeCombat(s, best);
					}
				}
			}
			for (auto& ps : g_pendingSummon) {
				if ((ps.wait -= a_delta) > 0) continue;
				const int now = CommandedNow(p) + static_cast<int>(g_ownSummons.size());
				const int cap = SummonCap(p);
				if (now > ps.before) {
					logger::info("classes: {} came as it should ({} summons up)", ps.name, now);
					continue;
				}
				// (Noah: "the Dremora is particularly strong" - the log: one cast, the Dremora came, and then a second was called
				// up beside it, again and again) at the cap Skyrim swaps its oldest for the new one - the count stays the same,
				// which is not a failed call
				if (now >= cap || ps.before >= cap) {
					logger::info("classes: {} cast at the cap ({}) - Skyrim's own swap, nothing added", ps.name, cap);
					continue;
				}
				while (!g_ownSummons.empty() && static_cast<int>(g_ownSummons.size()) >= cap) {  // (the oldest goes, as Skyrim's own do)
					if (auto a = g_ownSummons.front().first.get()) EndThrall(a.get());
					g_ownSummons.erase(g_ownSummons.begin());
				}
				const float yaw = p->GetAngleZ();
				const RE::NiPoint3 at = p->GetPosition() + RE::NiPoint3{ std::sin(yaw) * 220.0f, std::cos(yaw) * 220.0f, 0 };
				auto ref = p->PlaceObjectAtMe(ps.what, false);
				auto* actor = ref ? ref->As<RE::Actor>() : nullptr;
				if (!actor) {
					logger::warn("classes: {} could not be called up", ps.name);
					continue;
				}
				actor->SetPosition(at, true);
				static auto* playerFaction = RE::TESForm::LookupByID<RE::TESFaction>(0x00000DB1);
				if (playerFaction) actor->AddToFaction(playerFaction, 0);
				g_ownSummons.push_back({ actor->GetHandle(), std::min(ps.seconds, 90.0f) });  // (a called-up stand-in lasts as a summon spell does, never an hour)
				Console(actor, "SetPlayerTeammate 1");
				logger::info("classes: {} did not come - called up here for {:.0f} s", ps.name, std::min(ps.seconds, 90.0f));
			}
			std::erase_if(g_pendingSummon, [](const PendingSummon& ps) { return ps.wait <= 0; });
		}
		// your summons, all of them, gone (a class change away from the Summoner)
		void DismissSummons()
		{
			auto* p = RE::PlayerCharacter::GetSingleton();
			if (!p) return;
			int n = 0;
			for (auto& [h, t] : g_ownSummons) {
				if (auto a = h.get()) {
					EndThrall(a.get()), ++n;
				}
			}
			g_ownSummons.clear();
			g_pendingSummon.clear();
			for (auto& [h, t] : g_thralls) EndThrall(h.get().get());
			g_thralls.clear(), g_pendingThrall.clear();
			if (auto* mt = p->AsMagicTarget()) {  // (Skyrim's own summon spells on you: ended)
				std::vector<RE::ActiveEffect*> ends;
				if (auto* list = mt->GetActiveEffectList()) {
					for (auto* ae : *list) {
						if (ae && ae->effect && ae->effect->baseEffect && ae->effect->baseEffect->GetArchetype() == RE::EffectArchetypes::ArchetypeID::kSummonCreature) ends.push_back(ae);
					}
				}
				for (auto* ae : ends) ae->Dispel(true);
			}
			for (auto& h : RE::ProcessLists::GetSingleton()->highActorHandles) {  // (any left over: banished)
				if (auto a = h.get(); a && !a->IsDead() && a->IsCommandedActor() && a->GetCommandingActor().get() == p) {
					Gun::SummonGone(a->GetPosition());
					a->KillImmediate(), ++n;
				}
			}
			g_summonMarks.clear();
			logger::info("classes: summons dismissed ({} of ours, and Skyrim's own)", n);
		}
	}
	RE::TESObjectARMO* Underwear()
	{
		auto* dh = RE::TESDataHandler::GetSingleton();
		// (Noah, 2026-11-21: Phase 2) our own (tools/underwear.py: her briefs and bandeau, slot 52) - the Underwear mod's no longer
		auto* uw = dh ? dh->LookupForm<RE::TESObjectARMO>(gen::kUnderwear, gen::kPlugin) : nullptr;
		// (Noah, 2026-11-19: "remove the underwear item in my inventory and just make every player permanently wear underwear
		// under the armor or clothes ... so that there's never nude showing") non-playable: still worn under whatever you put on
		// (DressUnder, the equip watch), but never listed in the inventory, so it can't be dropped, sold or taken off by hand
		if (uw && !(uw->formFlags & RE::TESObjectARMO::RecordFlags::kNonPlayable)) {
			uw->formFlags |= RE::TESObjectARMO::RecordFlags::kNonPlayable;
		}
		return uw;
	}
	// (Noah, Dec 5: "the male underwear to match the female in style and color") his shorts are HIMBO's boxers' own shape in our linen
	// (tools/underwear.py): the body's own boxers, under them, are hidden - in either view, each time the body is drawn anew
	void HideBoxers(RE::PlayerCharacter* a_p)
	{
		for (const bool first : { false, true }) {
			auto* root = a_p->Get3D(first);
			if (!root) continue;
			RE::BSVisit::TraverseScenegraphGeometries(root, [](RE::BSGeometry* g) {
				if (g && g->name == "HIMBO - Boxers" && !g->GetAppCulled()) g->SetAppCulled(true);
				return RE::BSVisit::BSVisitControl::kContinue;
			});
		}
	}
	void DressUnder(bool a_anySex)
	{
		(void)a_anySex;   // (Dec 5: his too - every character wears ours)
		auto* p = RE::PlayerCharacter::GetSingleton();
		auto* uw = Underwear();
		auto* em = RE::ActorEquipManager::GetSingleton();
		if (!p || !uw || !em || p->IsDead() || !p->Is3DLoaded()) return;
		const bool male = !(p->GetActorBase() && p->GetActorBase()->IsFemale());
		// (ours is its own slot, not the body's: a robe or cuirass going on no longer pushes it off by itself - it comes off here
		// the moment the body is covered, so it never shows through what you wear, and goes back on the moment it isn't)
		auto* body = p->GetWornArmor(RE::BGSBipedObjectForm::BipedObjectSlot::kBody);
		const bool on = p->GetWornArmor(RE::BGSBipedObjectForm::BipedObjectSlot::kModPelvisSecondary) == uw;   // (slot 52)
		if (body && body != uw) {
			if (on) em->UnequipObject(p, uw, nullptr, 1, nullptr, false, false, false, true);
			return;
		}
		if (on) {
			if (male) HideBoxers(p);
			return;
		}
		if (p->GetItemCount(uw) <= 0) p->AddObjectToContainer(uw, nullptr, 1, nullptr);
		em->EquipObject(p, uw, nullptr, 1, nullptr, false, false, false, true);
	}
	// (Noah: "an enchanted dagger with a special ability" - Rift Stab) every fifth strike of the Riftblade on one of the night's
	// foes tears a small rift there: a Flame Atronach steps out and fights for you for 10 s (two at most)
	void RiftHit(RE::Actor* a_target)
	{
		(void)a_target;
		return;  // (Noah: the Riftblade is the Radiant Quarterstaff now - its rifts and atronachs replaced by the sword tier ladder)
		auto* p = RE::PlayerCharacter::GetSingleton();
		if (!p || !a_target || !Director::IsFoe(a_target)) return;
		static int hits = 0, bigHits = 0;
		static std::chrono::steady_clock::time_point last{};
		const auto now = std::chrono::steady_clock::now();
		if (now - last < std::chrono::milliseconds(120)) return;  // (one swing, one count)
		last = now;
		// (Noah: "the Riftblade hits mark that enemy, and your summons go after it")
		if (!a_target->IsDead()) g_summonMarks = { a_target->GetHandle() };
		// (Noah: "the abilities should change per level to a stronger form of the base") always the Flame Atronach, stronger
		// each tier: Base every 5th hit one for 10 s; I every 4th, 15 s, larger and tougher; II every 3rd, the potent
		// atronach, 20 s, two at once; III (Legendary) every 3rd, a great potent atronach, 25 s, three at once, and the
		// rift it steps out of bursts into flame
		const int t = std::clamp(Kit::RiftTier(), 0, 3);
		static constexpr int   kEvery[4] = { 5, 4, 3, 3 }, kCap[4] = { 1, 2, 2, 3 };
		static constexpr float kSecs[4] = { 10.0f, 15.0f, 20.0f, 25.0f }, kScale[4] = { 1.0f, 1.1f, 1.2f, 1.35f }, kHp[4] = { 1.0f, 1.4f, 1.8f, 2.4f };
		if (++hits < kEvery[t]) return;
		hits = 0;
		(void)bigHits;
		const float yaw = std::atan2(p->GetPosition().x - a_target->GetPosition().x, p->GetPosition().y - a_target->GetPosition().y);
		const RE::NiPoint3 at = a_target->GetPosition() + RE::NiPoint3{ std::sin(yaw) * 110.0f, std::cos(yaw) * 110.0f, 0.0f };
		auto* base = RE::TESForm::LookupByID<RE::TESNPC>(t >= 2 ? 0x0004E940 : 0x000204C0);  // (the Flame Atronach; from Tier II the potent one)
		if (!base) base = RE::TESForm::LookupByID<RE::TESNPC>(0x000204C0);
		const float secs = kSecs[t], scale = kScale[t], hpMul = kHp[t];
		const int   cap = kCap[t], tier = t;
		Tasks::Add([base, at, secs, cap, scale, hpMul, tier] {  // (out of the hit event: set down on the main thread's own turn)
			auto* pl = RE::PlayerCharacter::GetSingleton();
			Gun::FxBlast(tier >= 2 ? "firestorm" : "fireball", at + RE::NiPoint3{ 0, 0, 60.0f });
			if (tier >= 3) Gun::AreaHurt(at, 260.0f, 0.6f, "");  // (the Legendary rift bursts into flame)
			if (auto* a = RaiseAlly(pl, base, at, secs, 0.0f, cap)) {
				g_riftSummons.insert(a->GetFormID());
				if (g_riftSummons.size() > 200) g_riftSummons.clear();
				a->SetScale(scale);
				auto* av = a->AsActorValueOwner();
				const float top = av->GetPermanentActorValue(RE::ActorValue::kHealth);
				av->ModActorValue(RE::ACTOR_VALUE_MODIFIER::kPermanent, RE::ActorValue::kHealth, top * (hpMul - 1.0f));
				av->RestoreActorValue(RE::ActorValue::kHealth, 1.0e6f);
				static int told = 0;
				if (told++ < 10) logger::info("classes: Riftblade (tier {}) - a rift opens, {} steps out for {:.0f} s", tier, a->GetName(), secs);
			}
		});
	}
	bool IsRiftSummon(RE::Actor* a_actor) { return a_actor && g_riftSummons.contains(a_actor->GetFormID()); }
	bool IsRiftblade(RE::FormID a_source)
	{
		static auto* w = RE::TESDataHandler::GetSingleton()->LookupForm(gen::kRiftblade, gen::kPlugin);
		return w && w->GetFormID() == a_source;
	}
	bool IsOwnSummon(RE::Actor* a_actor)
	{
		return a_actor && (std::any_of(g_ownSummons.begin(), g_ownSummons.end(), [&](const auto& e) { return e.first.get().get() == a_actor; }) ||
		                   std::any_of(g_thralls.begin(), g_thralls.end(), [&](const auto& e) { return e.first.get().get() == a_actor; }) ||
		                   IsRiftSummon(a_actor));  // (the Riftblade's atronachs are your summons too: the Pact of the Host counts their kills)
	}
	void NoteCast(RE::FormID a_spell)
	{
		auto* p = RE::PlayerCharacter::GetSingleton();
		auto* sp = RE::TESForm::LookupByID<RE::SpellItem>(a_spell);
		if (!p || !sp) return;
		for (auto* e : sp->effects) {
			auto* mg = e ? e->baseEffect : nullptr;
			if (!mg || mg->GetArchetype() != RE::EffectArchetypes::ArchetypeID::kSummonCreature) continue;
			auto* what = mg->data.associatedForm ? mg->data.associatedForm->As<RE::TESBoundObject>() : nullptr;
			if (!what) continue;
			int before = CommandedNow(p) + static_cast<int>(g_ownSummons.size());
			// (Noah: "it only worked one time") at the cap, one called up here makes room itself - Skyrim never swaps ours
			while (before >= SummonCap(p) && !g_ownSummons.empty()) {
				if (auto a = g_ownSummons.front().first.get()) EndThrall(a.get());
				g_ownSummons.erase(g_ownSummons.begin());
				--before;
			}
			if (before >= SummonCap(p)) {
				logger::info("classes: {} cast at the cap ({}) - Skyrim swaps the oldest", sp->GetName(), before);
				return;
			}
			if (std::any_of(g_pendingSummon.begin(), g_pendingSummon.end(), [&](const PendingSummon& q) { return q.what == what; })) return;  // (one cast seen twice - both hands, or the cast and its release: one summon)
			g_pendingSummon.push_back({ what, 1.5f, std::max(30.0f, static_cast<float>(e->effectItem.duration)), before, sp->GetName() });
			return;
		}
	}

	// ---- (Noah, 2026-11-05: Blood made "Arcane / Spectral", blue-white) the Destruction ladder's three spells of ours and the
	// Spellsword's arcane blade - built from Apocalypse's own arcane effects (fxmap.ini arc_arcane, arcane_orb, arcane_burst,
	// arcane_ring); their damage on the one curve every Echo Altar spell shares (src/Arcana.cpp)
	namespace
	{
		int ArcaneKind(RE::FormID a_spell)   // 0 bolt, 1 orb, 2 tide, 3-5 the blade I-III, -1 not one
		{
			auto* dh = RE::TESDataHandler::GetSingleton();
			for (int k = 0; k < 6; ++k) if (auto* f = dh->LookupForm(gen::kArcaneSpell[k], gen::kPlugin); f && f->GetFormID() == a_spell) return k;
			return -1;
		}
		float ArcaneShare(RE::FormID a_spell)   // one hit's share of one of the night's dead
		{
			const int i = Arcana::IndexOf(RE::TESForm::LookupByID(a_spell));
			const float skyrimDmg = 20.0f * UpgradeMult(i >= 0 ? Arcana::Ups(i) : 0) * 0.45f * Arcana::Power();
			const float whole = std::max(1.0f, Director::RoundHealth());
			return skyrimDmg / whole;
		}
		// (once) the arcane spells' casting art in the hands: Apocalypse's Multivortex's; the top rung, Apocalypse's own Apocalypse,
		// its blinding flash taken off (Noah: "Apocalypse, smaller flash")
		void PatchArcane()
		{
			static bool done = false;
			if (done) return;
			done = true;
			auto* dh = RE::TESDataHandler::GetSingleton();
			const char* apoc = "Apocalypse - Magic of Skyrim.esp";
			auto* vortex = dh->LookupForm<RE::EffectSetting>(0x1A4A49, apoc);
			for (int k = 0; k < 6; ++k) {
				auto* sp = dh->LookupForm<RE::SpellItem>(gen::kArcaneSpell[k], gen::kPlugin);
				auto* m = sp && !sp->effects.empty() && sp->effects[0] ? sp->effects[0]->baseEffect : nullptr;
				if (m && vortex) m->data.castingArt = vortex->data.castingArt, m->data.light = vortex->data.light, m->data.castingSoundLevel = vortex->data.castingSoundLevel;
			}
			if (auto* sp = dh->LookupForm<RE::SpellItem>(0x023316, apoc)) {
				for (auto* e : sp->effects) {
					auto* m = e ? e->baseEffect : nullptr;
					if (!m) continue;
					m->data.imageSpaceMod = nullptr;
					if (auto* pr = m->data.projectileBase; pr && pr->data.explosionType) {
						auto* ex = pr->data.explosionType;
						ex->imageSpaceModifying = nullptr;
						ex->data.imageSpaceRadius = 0.0f;
						ex->data.radius *= 0.6f;
						logger::info("arcane: Apocalypse's flash taken off ({})", ex->GetFormEditorID());
					}
				}
			}
			logger::info("arcane: casting art {}", vortex ? "Apocalypse's Multivortex" : "not found");
		}
		void ArcaneCast(int a_kind, RE::FormID a_spell)
		{
			auto* p = RE::PlayerCharacter::GetSingleton();
			if (!p) return;
			const float share = ArcaneShare(a_spell);
			const RE::NiPoint3 from = Gun::SwingFrom(), dir = Gun::SwingDir();
			if (a_kind == 0) {  // "Arcane bolt" (Noah: "BOLT A") - a bolt of blue-white light through the first it strikes
				Gun::SlashSpec sl;
				sl.model = "CurseOfAlduin\\fx\\arc_arcane.nif";
				sl.from = from, sl.dir = dir, sl.speed = 1500.0f, sl.range = 2600.0f, sl.radius = 70.0f, sl.scale = 1.0f;
				sl.bolt = true, sl.stopOnHit = true;
				sl.damage = share * Director::RoundHealth() * gen::kRounds.hpScale;
				sl.onHit = [](RE::Actor* a, bool) { if (a) Gun::ElemBurst(5, a->GetPosition() + RE::NiPoint3{ 0, 0, 70.0f }, 0.45f, 0.0f, 0.5f); };
				Gun::Slash(sl);
			} else if (a_kind == 1) {  // "Mana Void orb" - the orb (Noah: "Bolt C, bigger") flies nearly flat, bursts ("ORB BURST B") and drags the dead in
				Gun::Lob("CurseOfAlduin\\fx\\arcane_orb.nif", from, dir * 1700.0f + RE::NiPoint3{ 0, 0, 60.0f }, 1.0f, [share](const RE::NiPoint3& at) {
					Gun::QueueFx("CurseOfAlduin\\fx\\arcane_burst.nif", at, 1.0f, 0.0f, 2.0f, false);
					Gun::BlastSound("lightmassive", at, 0.7f);
					Gun::AreaHurt(at, 300.0f, share, "");
					Gun::CycloneSpec cs;
					cs.model = "CurseOfAlduin\\fx\\arcane_burst.nif";
					cs.from = at, cs.fwd = { 0, 1, 0 }, cs.dist = 0.0f, cs.life = 1.4f, cs.size = 0.9f, cs.fec = -1, cs.share = share * 0.15f;
					cs.burst = [share](const RE::NiPoint3& c) { Gun::AreaHurt(c, 260.0f, share * 0.6f, ""); };
					Gun::ElemCyclone(std::move(cs));
				}, 0.0f, 200.0f);
			} else if (a_kind == 2) {  // "Lunar Tide" (Noah: "RING B") - a ring of arcane light bursts out round you and throws the dead back
				const RE::NiPoint3 at = p->GetPosition();
				Gun::QueueFx("CurseOfAlduin\\fx\\arcane_ring.nif", at, 1.0f, 0.0f, 2.0f, true);
				Gun::BlastSound("lightmassive", at, 0.8f);
				Gun::AreaHurt(at, 480.0f, share * 1.4f, "");
				for (auto* f : NearFoes(at, 480.0f, 20)) Gun::Knock(f, 1.0f);
			}
		}
	}
	// (Noah: "Arcane blade, our own" - "Chain at III") the Spellsword's arcane rung: each blade hit bursts in arcane light, wider at
	// II, and at III the burst leaps to two more of the dead (src/Events.cpp, the blade's hit)
	bool ArcaneBladeHit(RE::Actor* a_target, RE::SpellItem* a_spell)
	{
		const int k = a_spell ? ArcaneKind(a_spell->GetFormID()) : -1;
		if (k < 3 || !a_target) return false;
		const int   tier = k - 2;
		const float share = ArcaneShare(a_spell->GetFormID());
		const RE::NiPoint3 at = a_target->GetPosition();
		Gun::ElemBurst(5, at + RE::NiPoint3{ 0, 0, 70.0f }, tier >= 2 ? 0.8f : 0.5f, 0.0f, 0.5f);
		Gun::AreaHurt(at, tier >= 2 ? 220.0f : 110.0f, share, "");
		if (tier >= 3) {
			int n = 0;
			for (auto* f : NearFoes(at, 650.0f, 6)) {
				if (f == a_target || f->IsDead() || n >= 2) continue;
				++n;
				Gun::LightningArc(at + RE::NiPoint3{ 0, 0, 70.0f }, f->GetPosition() + RE::NiPoint3{ 0, 0, 70.0f }, 0.05f * n);
				Gun::ElemBurst(5, f->GetPosition() + RE::NiPoint3{ 0, 0, 70.0f }, 0.5f, 0.05f * n, 0.5f);
				Gun::AreaHurt(f->GetPosition(), 90.0f, share * 0.7f, "");
			}
		}
		return true;
	}
	bool ThrowFlask(RE::FormID a_spell);  // (below: the Alchemist's flasks)
	void TickAlchemy(float a_delta);
	namespace { const char* ArcModel(int a_key); }
	namespace
	{
		float g_wandTipMeasured = -1.0f;   // (the Carian Wand's tip along its +Y, read off the model you hold - WandOrb)
		// (Noah, Dec 12, 14:38: "The wands should be able to be used on left or right hand" - his picks "Yes, two wands", "Every wand")
		// which hand each wand is in: 0 the Carian Wand, 1 the Wandering Star, 2 any other (its tip's orb and its bolts leave that hand)
		bool g_wandLeft[3] = { false, false, false };
	}   // (the Carian Wand's tip along its +Y, read off the model you hold - WandOrb)
	// (Noah: "Destruction - Carian Wands ... Each cast fires a Carian bolt. Tier II: every 3rd cast is a great bolt that pierces")
	// (Noah: "one wand at a time"; "point like a staff, and holding the wand's attack should cast automatically every 2s
	// alternating fire, lightning and ice") held, Skyrim's staff cast keeps the wand pointed; a bolt leaves its tip at once and
	// every second after - fire, lightning, ice in turn. Tier II every 3rd is a great bolt; Tier III every 3rd also looses a
	// crossing volley (two more either side). Each bolt sounds as Skyrim's own Firebolt, Lightning Bolt or Ice Spike leaving the hand.
	namespace
	{
		float g_wandNext = 0.0f;   // seconds to the next bolt while the cast is held
		bool  g_wandHeld = false;
		bool  g_wandButton = false;   // the attack held with the wand drawn (Gun's buttons)
		RE::FormID g_wandEcho = 0;    // the spell the wand just loosed (its cast event, if Skyrim sends one, not taken twice)
		std::chrono::steady_clock::time_point g_wandEchoAt{};
		bool  g_wandEchoArmed = false;
		RE::BGSSoundDescriptorForm* ReleaseSound(RE::FormID a_spell)
		{
			auto* sp = RE::TESForm::LookupByID<RE::SpellItem>(a_spell);
			auto* mg = sp && !sp->effects.empty() && sp->effects[0] ? sp->effects[0]->baseEffect : nullptr;
			if (!mg) return nullptr;
			for (auto& sp2 : mg->effectSounds) if (sp2.id == RE::MagicSystem::SoundID::kRelease && sp2.sound) return sp2.sound;
			return nullptr;
		}
		// each of the five wands' tip along its model's +Y (Fulcimentum's SSS\\*Wand.nif): steel, stalhrim, glass, ebony, daedric
		float WandTipY(RE::TESObjectWEAP* a_w)
		{
			// (Noah, Nov 27: "the base level of the carian wand's glowing tip is ... in the wand's handle" - the wand is the Daedric one at
			// every tier now, his pick, but the base tier still read the steel wand's shorter tip) the Daedric wand's tip at every tier
			(void)a_w;
			// (Dec 2, his test: "its light isn't at its tip") measured off the wand in your hand (WandOrb): the far end of its model
			return g_wandTipMeasured > 0.0f ? g_wandTipMeasured : 36.0f;
		}
		RE::NiPoint3 WandTipAtY(RE::PlayerCharacter* a_p, float a_tipY, bool a_left);
		RE::NiPoint3 WandTip(RE::PlayerCharacter* a_p) { return WandTipAtY(a_p, WandTipY(CarianBlade()), g_wandLeft[0]); }
		RE::NiPoint3 WandTipAtY(RE::PlayerCharacter* a_p, float a_tipY, bool a_left)
		{
			// (the bolts loosed from the wand's own tip, where its orb hangs, in the body you're seen in; a wand in the left hand hangs on
			// its SHIELD node, Skyrim's own for the left hand's weapon)
			auto* cam = RE::PlayerCamera::GetSingleton();
			if (auto* root = a_p->Get3D(cam && cam->IsInFirstPerson())) {
				if (auto* wn = root->GetObjectByName(a_left ? "SHIELD" : "WEAPON")) {
					const auto at = wn->world.translate + (wn->world.rotate * RE::NiPoint3{ 0.0f, a_tipY, 0.0f }) * wn->world.scale;
					if (at.GetDistance(a_p->GetPosition()) < 400.0f) return Gun::ViewmodelToWorld(at);   // (first person: where the tip shows)
				}
			}
			if (auto* c = a_p->GetMagicCaster(a_left ? RE::MagicSystem::CastingSource::kLeftHand : RE::MagicSystem::CastingSource::kRightHand)) {
				if (auto* n = c->GetMagicNode()) {
					const auto at = n->world.translate;
					if (at.GetDistance(a_p->GetPosition()) < 400.0f) return at;
				}
			}
			return Gun::SwingFrom();
		}
	}
	namespace
	{
		// (Noah: "The wands spells needs to come from the wand tip and pulse and have slight recoil on each cast") each wand's
		// tip orb (0 the class wand, 1 the Wandering Star), its flare and its kick
		struct WandFx { RE::NiPointer<RE::NiAVObject> tip[2]; float pulse = 0.0f, kick = 0.0f, t = 0.0f; };
		WandFx g_wfx[3];   // (2: any other wand of the pack in your right hand)
	}
	// (Noah, Dec 21, 21:28: the Carian Wand's "casting visuals ... in sync with the projectiles shot and the wand sound effects") counted on the
	// very frame each shot leaves with its sounds: src/WeaponFx.cpp WandCastLight flares by it
	namespace { int g_wandShots = 0; }
	int WandShots() { return g_wandShots; }
	bool WandRayOn() { return RayPouring(); }
	void WandKick(int a_slot)
	{
		if (a_slot < 0 || a_slot > 2) return;
		++g_wandShots;
		g_wfx[a_slot].pulse = 1.0f;   // (Noah: "remove the wand recoil effect" - the tip's flare alone)
		Forms::Play(gen::Sound::wand_pulse);   // (Noah: "a sound effect while casting that matches the pulsing animation" - a deep arcane thrum)
	}
	RE::NiPoint3 WandTipAt(float a_tipY, bool a_left)
	{
		auto* p = RE::PlayerCharacter::GetSingleton();
		return p ? WandTipAtY(p, a_tipY, a_left) : RE::NiPoint3{};
	}
	// (Noah: "only a small compact light blue orb looking like compact magic that brightens when casting at the very tip of the
	// wand's model on each of the models") our little orb (tools/wandtip.py) hung on the wand itself, at its tip, in both bodies -
	// held, it glows and breathes; each cast it flares
	void WandOrb(int a_slot, float a_tipY, bool a_inHand, bool a_held, float a_delta, bool a_left)
	{
		if (a_slot < 0 || a_slot > 2) return;
		g_wandLeft[a_slot] = a_left;
		auto* p = RE::PlayerCharacter::GetSingleton();
		if (!p) return;
		auto& F = g_wfx[a_slot];
		F.pulse = std::max(0.0f, F.pulse - a_delta * 4.0f);
		F.kick = std::max(0.0f, F.kick - a_delta * 9.0f);
		F.t += a_delta;
		const float glow = a_held ? 1.25f + 0.08f * std::sin(F.t * 9.0f) : 0.75f + 0.04f * std::sin(F.t * 2.5f);
		for (int v = 0; v < 2; ++v) {
			auto* root = p->Get3D(v == 1);
			auto* wn = a_inHand && root ? root->GetObjectByName(a_left ? "SHIELD" : "WEAPON") : nullptr;
			auto* node = wn ? wn->AsNode() : nullptr;
			if (!node) {
				if (F.tip[v] && F.tip[v]->parent) F.tip[v]->parent->DetachChild2(F.tip[v].get());
				continue;
			}
			// (Noah, Dec 15: "the wand reference models and effects I would want on them are shown in the reference images") the wands built
			// from his pictures carry their own motes and sparks (src/WeaponFx.cpp, off their EME_/EMC_ nodes): no orb on them
			if (node->GetObjectByName("EME_000") || node->GetObjectByName("MW_gem")) {
				if (F.tip[v] && F.tip[v]->parent) F.tip[v]->parent->DetachChild2(F.tip[v].get());
				if (a_slot == 0) g_wandTipMeasured = 38.5f;
				continue;
			}
			if (!F.tip[v]) F.tip[v] = Gun::LoadModel("CurseOfAlduin\\fx\\wandtip.nif");
			if (!F.tip[v]) continue;
			if (F.tip[v]->parent != node) {
				if (F.tip[v]->parent) F.tip[v]->parent->DetachChild2(F.tip[v].get());
				node->AttachChild(F.tip[v].get(), true);
			}
			// (Dec 2, his test: the light not at the tip) the tip read off the model itself: the far end of its bounds along the wand
			float tipY = a_tipY;
			// (Dec 3: "the glowing orb is not at the tip of the wand" - the measure below took the wand's glow, hung on the same node and
			// longer than the wand, for the wand) our own Elder Wand (tools/classweapons.py: its point at 39.5 along +Y) by its shape's
			// name: the orb just inside its point
			if (a_slot == 0 && node->GetObjectByName("Wand:0")) {
				tipY = 38.5f;
				if (std::abs(g_wandTipMeasured - tipY) > 0.1f) {
					g_wandTipMeasured = tipY;
					if (static int told = 0; told++ < 6) logger::info("classes: the Elder Wand's tip at {:.1f} along it", tipY);
				}
			} else if (a_slot == 0) {
				for (auto& ch : node->GetChildren()) {
					if (!ch || ch.get() == F.tip[v].get() || ch->worldBound.radius < 5.0f || ch->worldBound.radius > 200.0f) continue;
					const auto& W = node->world;
					const RE::NiPoint3 local = (W.rotate.Transpose() * (ch->worldBound.center - W.translate)) / std::max(0.01f, W.scale);
					const float r = ch->worldBound.radius / std::max(0.01f, W.scale);
					const float y = local.y + r * 0.9f;
					if (y > 10.0f && y < 120.0f) {
						tipY = y;
						if (std::abs(g_wandTipMeasured - y) > 1.0f) {
							g_wandTipMeasured = y;
							if (static int told = 0; told++ < 6) logger::info("classes: the wand's tip measured at {:.1f} along it (was {:.1f})", y, a_tipY);
						}
					}
					break;
				}
			}
			F.tip[v]->local.translate = RE::NiPoint3{ 0.0f, tipY, 0.0f };
			F.tip[v]->local.rotate = RE::NiMatrix3{};
			F.tip[v]->local.scale = glow + 1.1f * F.pulse;
			RE::NiUpdateData ud;
			F.tip[v]->Update(ud);
		}
	}
	// after the animation each frame (Gun's pose hook): a cast's kick - the wand hand tipped up and back a moment
	void PoseWand(RE::PlayerCharacter* a_p)
	{
		const float k = std::max(g_wfx[0].kick, g_wfx[1].kick);
		if (!a_p || k < 0.01f) return;
		auto* cam = RE::PlayerCamera::GetSingleton();
		if (!cam || !cam->cameraRoot) return;
		const auto& cw = cam->cameraRoot->world.rotate;
		RE::NiPoint3 ax{ cw.entry[0][0], cw.entry[1][0], cw.entry[2][0] };   // (the camera's right: tipped about it, the tip lifts)
		const RE::NiPoint3 fwd{ cw.entry[0][1], cw.entry[1][1], cw.entry[2][1] };
		if (ax.Length() < 1e-3f) return;
		ax.Unitize();
		const float e = k * k * (3.0f - 2.0f * k);   // (sharp out, eased back)
		const float a = 0.17f * e, c = std::cos(a), sn = std::sin(a), t = 1.0f - c;
		RE::NiMatrix3 M;
		M.entry[0][0] = t * ax.x * ax.x + c, M.entry[0][1] = t * ax.x * ax.y - sn * ax.z, M.entry[0][2] = t * ax.x * ax.z + sn * ax.y;
		M.entry[1][0] = t * ax.x * ax.y + sn * ax.z, M.entry[1][1] = t * ax.y * ax.y + c, M.entry[1][2] = t * ax.y * ax.z - sn * ax.x;
		M.entry[2][0] = t * ax.x * ax.z - sn * ax.y, M.entry[2][1] = t * ax.y * ax.z + sn * ax.x, M.entry[2][2] = t * ax.z * ax.z + c;
		for (const bool first : { false, true }) {
			auto* root = a_p->Get3D(first);
			auto* hand = root ? root->GetObjectByName("NPC R Hand [RHnd]") : nullptr;
			auto* par = hand ? hand->parent : nullptr;
			if (!hand || !par) continue;
			const RE::NiMatrix3 world = M * hand->world.rotate;
			const RE::NiPoint3  at = hand->world.translate - fwd * (3.0f * e);
			const RE::NiMatrix3 pt = par->world.rotate.Transpose();
			hand->local.rotate = pt * world;
			hand->local.translate = (pt * (at - par->world.translate)) / std::max(0.01f, par->world.scale);
			RE::NiUpdateData ud;
			hand->Update(ud);
		}
	}
	void WandCast()
	{
		auto* p = RE::PlayerCharacter::GetSingleton();
		auto* w = CarianBlade();
		if (!p || !w) return;
		const int t = std::max(0, Kit::TierOfWeapon(w));
		// (the ladder) the wand's heavy is its held cast: at Tier III with the meter full, the cast lets Starfall go first
		static int turn = 0, casts = 0, last = -1;
		++casts;
		// (Noah: "instead of it firing a great bolt every third cast, it should be every other cast. And it should shoot randomly
		// between fire, lightning, and ice ... so that all the elements are cycled through with the great cast") every 2nd bolt
		// the great one, its element in turn - fire, lightning, ice - so each comes round; the bolts between them at random
		// (never the same element twice running)
		const bool third = casts % 2 == 0;
		const bool great = t >= 2 && third;
		const RE::NiPoint3 dir = Gun::SwingDir();
		const RE::NiPoint3 from = WandTip(p);
		static constexpr int kOrder[3] = { 4, 6, 5 };                                     // fire, lightning, ice (ArcModel's bolts)
		static constexpr RE::FormID kSnd[3] = { 0x0012FCD5, 0x0002DD2A, 0x0002B96C };    // Firebolt, Lightning Bolt, Ice Spike
		int k = 0;
		if (third) k = turn++ % 3;
		else {
			static std::mt19937 rng{ std::random_device{}() };
			do k = static_cast<int>(rng() % 3); while (k == last);
		}
		last = k;
		const int bolt = kOrder[k];
		if (auto* snd = ReleaseSound(kSnd[k])) Audio::Game(snd->GetFormID(), p, great ? 1.0f : 0.85f);
		WeaponFx::Pulse();   // (Noah, Nov 29 evening: the tip "pulses lightly each cast with the cast sound effect")
		auto fire = [&](const RE::NiPoint3& d, float sizeMul, float shareMul) {
			Gun::SlashSpec sl;
			sl.model = ArcModel(bolt);
			sl.from = from;
			sl.dir = d;
			sl.roll = Gun::SwingRoll(d);
			sl.range = 1400.0f + 200.0f * std::min(t, 3);
			sl.bolt = true, sl.speed = 1150.0f;
			sl.keepFrom = true;   // (Noah: "make sure the spells come from the wands tip and not the players chest")
			sl.scale = (1.1f + 0.15f * std::min(t, 3)) * sizeMul;
			sl.share = BladeShare(w) * (0.7f + 0.3f * Arcana::Power()) * (t >= 1 ? UpgradeMult(t) / std::max(0.01f, UpgradeMult(1)) : 0.6f) * shareMul;
			sl.flingKill = 16.0f;
			// (Noah, twice: "the carian wand impact animations need to be 50% smaller ... Only Ice doesnt have a impact animation"
			// - the halving had gone on a small burst laid over the hit, not on the bolt's own shatter, which is what shows)
			sl.shatter = 0.5f;
			if (bolt == 5) sl.shatterFx = "CurseOfAlduin\\fx\\burst_wandfrost.nif";   // (ice's own shatter: Skyrim's small frost impact was too small to see)
			sl.onHit = [bolt](RE::Actor* a, bool) {
				if (!a) return;
				static constexpr const char* kHit[3] = { "fireball", "frost", "runeshock" };
				Gun::BlastSound(kHit[std::clamp(bolt - 4, 0, 2)], a->GetPosition() + RE::NiPoint3{ 0, 0, 70.0f }, 0.6f);
				// (Noah: "the carian wand impact animations need to be 50% smaller I also noticed Only Ice doesnt have a impact
				// animation") half the size; ice's own burst (Skyrim's small frost impact) too small to see at that: the Ice
				// Storm's impact in its place (fxmap.ini burst_wandfrost.nif)
				// (the burst you see is the bolt's own shatter where it strikes - sl.shatter below; none more here)
			};
			Gun::Slash(sl);
		};
		fire(dir, great ? 1.8f : 1.0f, great ? 2.0f : 1.0f);
		if (t >= 3 && third) {   // the crossing volley: two more, either side
			for (const float a : { -0.18f, 0.18f }) {
				RE::NiPoint3 d{ dir.x * std::cos(a) - dir.y * std::sin(a), dir.x * std::sin(a) + dir.y * std::cos(a), dir.z };
				fire(d, 1.0f, 0.8f);
			}
		}
	}
	// every frame: the held cast's bolts, and the wand kept to one, in the right hand
	// (Noah: "only the ascent level wand is doing the casting animation. Can you make sure it's all of them?") the wand carries
	// its cast from the moment the game loads, at every tier - not only once the kit has been synced
	void WandReady()
	{
		auto* w = CarianBlade();
		auto* en = RE::TESDataHandler::GetSingleton()->LookupForm<RE::EnchantmentItem>(gen::kCarianWandEnch, gen::kPlugin);
		if (!w || !en) return;
		w->formEnchanting = en, w->amountofEnchantment = 100;
		// (Noah, Dec 14: "Remove the idle sound effect for the carian wand when holding it") its cast makes no sound of its own - not the
		// staff's ready hum, not the cast loop, not its unseen carrier's flight; the pebbles and the ray carry their own sounds
		if (static bool hush = false; !hush) {
			hush = true;
			for (auto* e : en->effects) {
				auto* m = e ? e->baseEffect : nullptr;
				if (!m) continue;
				for (auto& snd : m->effectSounds) snd.sound = nullptr;
				m->data.castingSoundLevel = RE::SOUND_LEVEL::kSilent;
				if (auto* pr = m->data.projectileBase) pr->data.activeSoundLoop = nullptr, pr->data.countdownSound = nullptr, pr->data.deactivateSound = nullptr;
			}
			logger::info("wand: the Carian Wand's cast made silent (no idle hum)");
		}
	}
	void WandButton(bool a_down) { g_wandButton = a_down; }
	bool WandCasting() { return g_wandButton; }
	// (Noah, Dec 12, 22:09: "For all wands can you make sure the projectil or beam casted from them doesn't shoot until right at the end of
	// the wand casting animation?") the aimed cast sends "MRh_SpellFire_Event" (the left hand's MLh_) as its arm comes out to the end of
	// the move - 0.31 s after BeginCastRight, filmed - and only then does a wand loose its first shot; if the event never comes (no cast
	// played), 0.6 s held stands in for it
	namespace { std::atomic<bool> g_wandFired{ false }; }
	void WandSpellFire(bool a_fired) { g_wandFired = a_fired; }
	// (Noah, Dec 15: after a jump the held wand fired on landing with no cast played - "make it so that the wand doesn't shoot until
	// after the casting animation has been drawn") the 0.6 s stand-in is gone: no cast seen, no shot
	bool WandCastReady(float) { return g_wandFired.load(); }
	bool WandInHand(bool a_left)
	{
		auto* p = RE::PlayerCharacter::GetSingleton();
		return p && CarianBlade() && p->GetEquippedObject(a_left) == CarianBlade() && p->AsActorState()->IsWeaponDrawn();
	}
	bool WandInHand() { return WandInHand(false) || WandInHand(true); }
	// (Noah, 2026-11-19: the game crashed when "I put Summon Wolf on my left hand ... it was just spamming the Summon every shot" -
	// "make the wands only work with Destruction spells from its class ... There has to be a spell on the opposite hand for the
	// wand to use as shots") the wand looses only a Destruction mage's spell: one of Destruction's school, or one of the Echo
	// Altar's Destruction spells (its kit and armory); anything else - a summons, a ward, a heal, or nothing at all - and it's still
	bool WandSpellOk(const RE::SpellItem* a_sp)
	{
		if (!a_sp || Get() != coffer::kDestruction || a_sp->GetSpellType() != RE::MagicSystem::SpellType::kSpell) return false;
		if (a_sp->GetAssociatedSkill() == RE::ActorValue::kDestruction) return true;
		static std::vector<RE::FormID> kit;
		if (kit.empty()) {
			auto* dh = RE::TESDataHandler::GetSingleton();
			for (const auto& c : coffer::kSpells) {
				if (c.cls != coffer::kDestruction || !dh) continue;
				if (auto* f = dh->LookupForm(c.id, c.plugin)) kit.push_back(f->GetFormID());
			}
			if (kit.empty()) kit.push_back(0);
		}
		return std::find(kit.begin(), kit.end(), a_sp->GetFormID()) != kit.end();
	}
	// (Dec 3, his trails ask: "finish the still open builds") the weapons that wear no look of their own - the Dragon Slayer's
	// saber (its glow taken off at his note: "only the engravings on the blade") and the Tablet's weapons - still leave a trail:
	// a particle-only shader laid on the weapon in your hand alone (its node), gold, denser each tier (the Tablet's: Tier II's)
	void TickWeaponTrail(float a_delta)
	{
		static float tick = 0;
		if ((tick -= a_delta) > 0) return;
		tick = 0.4f;
		auto* p = RE::PlayerCharacter::GetSingleton();
		if (!p || !p->Is3DLoaded()) return;
		auto* dh = RE::TESDataHandler::GetSingleton();
		auto shaderOf = [&](int a_n) -> RE::TESEffectShader* {
			auto* m = dh->LookupForm<RE::EffectSetting>(gen::kBladeVizFx[9][std::clamp(a_n, 1, 3) - 1], gen::kPlugin);
			return m ? m->data.enchantShader : nullptr;
		};
		auto* obj = p->GetEquippedObject(false);
		auto* w = obj ? obj->As<RE::TESObjectWEAP>() : nullptr;
		RE::TESEffectShader* want = nullptr;
		if (w && p->AsActorState()->IsWeaponDrawn()) {
			if (w == Slayer() && Kit::TierOfWeapon(w) >= 1) want = shaderOf(Kit::TierOfWeapon(w));
			else if (Tablet::IsTablet(w)) want = shaderOf(2);
		}
		RE::NiAVObject* n3 = nullptr; RE::NiAVObject* n1 = nullptr;
		if (want) {
			if (auto* r = p->Get3D(false)) n3 = r->GetObjectByName("WEAPON");
			if (auto* r = p->Get3D(true)) n1 = r->GetObjectByName("WEAPON");
		}
		static RE::TESEffectShader* had = nullptr;
		static RE::NiAVObject* had3 = nullptr; static RE::NiAVObject* had1 = nullptr;
		if (want == had && n3 == had3 && n1 == had1) return;
		// take ours off (only the gold trail's three shaders: no look's own enchantment wears them)
		RE::TESEffectShader* gold[3] = { shaderOf(1), shaderOf(2), shaderOf(3) };
		if (auto* pl = RE::ProcessLists::GetSingleton()) pl->ForEachShaderEffect([&](RE::ShaderReferenceEffect* e) {
			if (e && !e->finished && e->target.get().get() == p && e->effectData && (e->effectData == gold[0] || e->effectData == gold[1] || e->effectData == gold[2]))
				e->finished = true, e->lifetime = 0.0f;
			return RE::BSContainer::ForEachResult::kContinue;
		});
		had = want, had3 = n3, had1 = n1;
		if (!want) return;
		if (n3) p->ApplyEffectShader(want, -1.0f, nullptr, false, false, n3, false);
		if (n1) p->ApplyEffectShader(want, -1.0f, nullptr, false, false, n1, false);
		if (static int told = 0; told++ < 8) logger::info("classes: {}'s trail laid on the weapon in hand (third {} first {})", w ? w->GetName() : "?", n3 != nullptr, n1 != nullptr);
	}
	void TickWand(float a_delta)
	{
		auto* p = RE::PlayerCharacter::GetSingleton();
		auto* w = CarianBlade();
		if (!p || !w || !p->Is3DLoaded()) return;
		// (Noah: "the wands shouldn't have an element animation on the wand in hand") its held cast hangs no casting art or light
		// on the hand - the little blue orb at its tip is its only look (TickWandTip)
		if (static bool bare = false; !bare && w->formEnchanting && !w->formEnchanting->effects.empty() && w->formEnchanting->effects[0]) {
			bare = true;
			if (auto* me = w->formEnchanting->effects[0]->baseEffect) {
				me->data.castingArt = nullptr, me->data.light = nullptr, me->data.enchantEffectArt = nullptr;
				// (Dec 2, his test: "at base the wand is solid blue") with no shader of its own, Skyrim dressed the enchanted wand
				// in its default enchantment glow: ours that draws nothing is its shader now
				me->data.enchantShader = RE::TESDataHandler::GetSingleton()->LookupForm<RE::TESEffectShader>(gen::kNoGlowShader, gen::kPlugin);
			}
		}
		// (Dec 3, his trails ask) from Tier I the wand's cast wears its look's trail - particles born on the wand that stay in the
		// world as it moves, nothing over the wand itself (the Carian look's own shader, tools/gen_esp.py bv_carian_*); at Base, none
		if (w->formEnchanting && !w->formEnchanting->effects.empty() && w->formEnchanting->effects[0]) {
			if (auto* me = w->formEnchanting->effects[0]->baseEffect) {
				static int shownTier = -2;
				const int t = Kit::TierOfWeapon(w);
				if (t != shownTier) {
					shownTier = t;
					auto* dh = RE::TESDataHandler::GetSingleton();
					RE::TESEffectShader* sh = nullptr;
					if (t >= 1) if (auto* look = dh->LookupForm<RE::EffectSetting>(gen::kBladeVizFx[1][std::clamp(t, 1, 3) - 1], gen::kPlugin)) sh = look->data.enchantShader;
					me->data.enchantShader = sh ? sh : dh->LookupForm<RE::TESEffectShader>(gen::kNoGlowShader, gen::kPlugin);
					logger::info("classes: the Carian Wand at tier {} - {}", t, sh ? "its trail" : "no glow");
				}
			}
		}
		bool held = false;
		// (Dec 12, his pick "Every wand": either hand - the right when it is in both)
		const bool left = p->GetEquippedObject(false) != w && p->GetEquippedObject(true) == w;
		const bool inHand = WandInHand(left);
		if (!inHand) g_wandButton = false;
		if (inHand) {
			auto* c = p->GetMagicCaster(left ? RE::MagicSystem::CastingSource::kLeftHand : RE::MagicSystem::CastingSource::kRightHand);
			const bool casting = c && c->currentSpell && w->formEnchanting && c->currentSpell == w->formEnchanting &&
			                     (c->state.get() == RE::MagicCaster::State::kCasting || c->state.get() == RE::MagicCaster::State::kCharging);
			// (Noah: "Letting go of casting should stop the wand from casting and holding attack should start the casting") the
			// attack button alone says: held, it casts; let go, it stops - Skyrim's own staff cast cut short with it
			// (Noah, Nov 27 final - the wand's own moves, src/ClassMoves.inl: a tap looses a glintstone bolt, 0.5 s between shots;
			// a hold channels the Arcane Ray, which costs magicka; every 25th bolt, Starfall) the wand is Destruction's own: no
			// spell in the other hand is needed any more
			const bool ok = Get() == coffer::kDestruction;
			held = g_wandButton && ok;
			if (static float told = 0; (told -= a_delta) <= 0 && g_wandButton && !ok) {
				told = 12.0f;
				Hud::Moment("THE CARIAN WAND ANSWERS ONLY A BATTLE-MAGE", "Change your class at an Echo Altar, or on the Tester's Kit's \"Your class\" row.", 7.0f);   // (Dec 23: he held it as a Doomcaller, and nothing told him why)
			}
			if (!held && casting && c) c->InterruptCast(false);
		}
		static float heldFor = 0.0f;
		static bool  wasHeld = false;
		g_wandNext = std::max(0.0f, g_wandNext - a_delta);
		SetBeamCarrier(gen::kMgefWandHold, w && WandRays(w) ? gen::kBeamArcane : 0);   // (Dec 15: the Legendary ray Skyrim's own beam)
		if (held) {
			heldFor += a_delta;
			// (Dec 2, his ask: "revert the wand back to the original casting when holding it fires a spell every half a second")
			// held, a bolt leaves its tip at once and every 0.5 s after, at every tier (the Arcane Ray it channelled from Tier II
			// is retired; which spell each tier fires is his pick on the Weapons tab - until then, the glintstone bolt)
			const bool ready = WandCastReady(heldFor);   // (Dec 12, 22:09: nothing leaves the wand before its cast's arm is out)
			if (WandRays(w) && inHand) RayTick(p, ready ? w : nullptr, a_delta);   // (Dec 12: the Legendary Arcane ray pours while held)
			else if (ready && g_wandNext <= 0.0f && inHand) {
				g_wandNext = WandEvery(w);   // (Dec 12: the Storm of pebbles four a second, the others twice)
				WandSpell(p, w);   // (his picks, Dec 3 and Dec 12: each tier's own spell - src/ClassMoves.inl)
			}
		} else {
			if (wasHeld) RayStop();
			heldFor = 0.0f;
		}
		if (!inHand) RayStop();
		if (!held || !inHand) RayTick(p, nullptr, a_delta);   // (the ray drawing back into the tip after you let go)
		wasHeld = held;
		g_wandHeld = held;
		WandOrb(0, WandTipY(w), inHand, held, a_delta, left);
		// (Noah: "only allowed to hold one wand at a time") never two in the pack (Dec 12, his picks "Every wand" and "Yes, two wands":
		// either hand now, and another wand in the other)
		if (ItemMenusOpen()) return;
		static float check = 0.0f;
		if ((check -= a_delta) > 0) return;
		check = 0.5f;
		auto* em = RE::ActorEquipManager::GetSingleton();
		if (!w->formEnchanting || w->amountofEnchantment == 0) WandReady();
		(void)em;
		if (const int n = p->GetItemCount(w); n > 1) {
			p->RemoveItem(w, n - 1, RE::ITEM_REMOVE_REASON::kRemove, nullptr, nullptr);
			logger::info("classes: {} spare Carian Wand(s) taken away - one wand at a time", n - 1);
		}
	}
	namespace { bool AlchCast(RE::FormID a_spell); bool DestCast(RE::FormID a_spell); bool ShoutCast(RE::FormID a_spell); bool NecroCast(RE::FormID a_spell); int CastMoveFor(RE::FormID a_spell); }   // (src/AlchSpells.inl, src/DestSpells.inl)
	// (Dec 25) each spell's own casting animation (src/CastPlay.inl), asked every frame: remembered
	int CastMoveOf(RE::FormID a_spell)
	{
		if (!a_spell) return -1;
		static RE::FormID last[4]{};
		static int        move[4]{}, at = 0;
		for (int i = 0; i < 4; ++i) if (last[i] == a_spell) return move[i];
		const int m = CastMoveFor(a_spell);
		last[at] = a_spell, move[at] = m, at = (at + 1) % 4;
		return m;
	}
	bool CastFuses(int a_a, int a_b)
	{
		auto tap = [](int m) { return m == kCastFire || m == kCastLance || m == kCastDart || m == kCastRift; };
		return a_a != a_b && tap(a_a) && tap(a_b);
	}
	bool OnCast(RE::FormID a_spell)
	{
		if (g_wandEchoArmed && a_spell == g_wandEcho && std::chrono::steady_clock::now() - g_wandEchoAt < std::chrono::milliseconds(150)) {
			g_wandEchoArmed = false;
			return true;
		}
		PatchArcane();
		if (const int k = ArcaneKind(a_spell); k >= 0 && k < 3) { ArcaneCast(k, a_spell); return true; }
		if (AlchCast(a_spell)) return true;   // (Dec 9: the Alchemist's six spells - src/AlchSpells.inl)
		if (DestCast(a_spell)) return true;   // (Dec 11: the Battle-mage's six spells - src/DestSpells.inl)
		if (ShoutCast(a_spell)) return true;   // (Dec 22: the Doomcaller's six shouts - src/DoomShouts.inl)
		if (NecroCast(a_spell)) return true;   // (Dec 15: the Necromancer's six undead - src/NecroSummons.inl)
		if (ThrowFlask(a_spell)) return true;
		if (CarianBlade() && CarianBlade()->formEnchanting && a_spell == CarianBlade()->formEnchanting->GetFormID()) return true;   // (its bolts: TickWand, while held)
		if (auto* horn = WyrmSpell(); horn && a_spell == horn->GetFormID()) {
			WyrmCast();   // (the Call of the Violet Wyrm: WyrmHorn.inl)
			return true;
		}
		auto* tome = TomeSpell();
		if (!tome || a_spell != tome->GetFormID()) return false;
		auto* p = RE::PlayerCharacter::GetSingleton();
		if (!p) return true;
		// (Noah: "no cast cooldown") as often as your magicka allows
		const auto foes = NearFoes(p->GetPosition(), 2600.0f, 6);
		if (foes.empty()) {
			Hud::Banner("The Six Fires find nothing to burn", 2.0f);
			return true;
		}
		// (the class audit: nine casts on the same bodies within a quarter second took one share between them - the wonder hit
		// softer than a plain bolt) its six fires each burst on their foe for a real share, every 8 s; only the six element
		// ladders (Fire, Frost, Shock, Sun, Blood, Runes), as its name says
		// (Noah: "the tome of six fires needs to be updated with the current max tier for all the element spells") every fire at
		// the top of the curve - the ladder's last rung, fully Ascended (a kit item's highest tier) - whatever your own are
		int k = 0;
		const bool legend = AfterSovngarde();
		const float pf = 0.7f + 0.3f * Arcana::Power();
		const int kTopTier = legend ? kWonderUps + 1 : kWonderUps;  // (Noah: "the wonder weapons should be the strongest weapons for their class") above any kit spell's highest tier (13)
		for (auto* f : foes) {
			if (f && !f->IsDead()) Gun::AreaHurt(f->GetPosition(), 150.0f, 0.6f * UpgradeMult(kTopTier) * pf, "");
		}
		for (const auto& s : coffer::kSpells) {
			if (s.cls != coffer::kDestruction || s.ladder > 5) continue;
			const int idx = static_cast<int>(&s - coffer::kSpells.data());
			RE::Actor* t = foes[k % foes.size()];
			const bool top = s.rung == s.rungs, third = legend && s.rung == 3;
			if (!top && !third) continue;
			// the spell held at its highest tier until its fire has landed (a few seconds), then given back as it was
			if (auto it = std::find_if(g_tomeHeld.begin(), g_tomeHeld.end(), [&](auto& h) { return h.first == idx; }); it == g_tomeHeld.end()) g_tomeHeld.push_back({ idx, Arcana::Level(idx) });
			Arcana::SetLevel(idx, kTopTier - Arcana::TierOfRung(idx));
			if (top) CastFrom(p, Arcana::Spell(idx), t), ++k;
			else CastFrom(p, Arcana::Spell(idx), foes[(k + 1) % foes.size()]);
		}
		g_tomeHold = 3.0f;
		Gun::FxBlast("fireball", p->GetPosition() + RE::NiPoint3{ 0, 0, 90.0f });
		logger::info("classes: the Six Fires on {} foes{}", foes.size(), legend ? " (Legendary)" : "");
		return true;
	}


	// every frame: the spells' costs, the summons, the flasks, the Staff of Magnus, cooldowns
	// (Noah: "I can't see anything in first person") the armour aura's model, hidden every frame you look out of your own eyes
	// (Noah, Nov 27 final - the armour sets' looks, his picks: the Summoner Sheen (Legendary + Embers), Destruction Embers (+ Sheen),
	// the Alchemist Mantle (+ Sheen), the Spellsword Sheen (+ Embers); each in the class's colour, stronger each tier) two arts hung
	// on you - the Mantle (Auriel's sun aura, small and soft) and the Embers (tools/auraembers.py) - and the Sheen, a rim of light
	// round you (an effect shader); the arts hidden whenever you look out of your own eyes
	struct AuraArt
	{
		std::uint32_t                 id = 0;
		RE::NiPointer<RE::NiAVObject> node;
		bool                          wait = false;
		int                           tier = 0, cls = 0, key = 0;
		RE::NiAVObject*               painted = nullptr;
		int                           paintedAt = -1, paintedCls = -1, paintedKey = -1;
	};
	AuraArt g_auras[2]{ { gen::kArmAura }, { gen::kArmEmbers } };   // [0] the Mantle, [1] the Embers
	// the class's colour: the Summoner's sun, Destruction's violet, the Alchemist's shadowfire, the Spellsword's element
	int AuraColour(int a_cls);
	void PaintAuraModel(int a_i, RE::NiAVObject* a_o, int a_cls, int a_tier)
	{
		static constexpr const char* kPal[8] = { "sun", "void", "shadow", "fire", "frost", "shock", "iceblue", "blue" };   // (Dec 5: [1] the Summoner's dark purple - its sheen and trail the violet ones)
		const int col = std::clamp(AuraColour(a_cls), 0, 7);
		// (Noah: "make it a lot smaller ... just on the outside of the armor set ... very subtle") the Mantle a faint glow close to
		// the body; the Embers brighter, each tier more
		if (a_i == 0) {
			Gun::PaintAura(a_o, kPal[col], 0.16f + 0.04f * a_tier);
			a_o->local.scale = 0.55f;
		} else {
			Gun::PaintAura(a_o, kPal[col], 0.45f + 0.15f * a_tier);
		}
		RE::NiUpdateData ud;
		a_o->Update(ud);
		auto& A = g_auras[a_i];
		A.painted = a_o, A.paintedAt = a_tier, A.paintedCls = a_cls, A.paintedKey = col;
	}
	namespace
	{
		// (Noah: "make sure all of the wand models that are in our mod pack have that same glowing tip effect as the carian
		// wand") every wand model the pack has (Fulcimentum's SSS\*Wand*.nif) and its tip along +Y, measured from each model
		// (tools/modelconv/nifrange.cpp: its farthest reach up its length, the orb set just inside it, as the Carian Wand's)
		float OtherWandTipY(RE::TESObjectWEAP* a_w)
		{
			static constexpr std::pair<std::string_view, float> kTips[] = {
				{ "woodwand1.nif", 37.0f }, { "steelwand.nif", 20.0f }, { "stahlrimwand.nif", 37.5f }, { "glasswand.nif", 33.5f },
				{ "ebonywand.nif", 39.0f }, { "daedricwand.nif", 36.0f }, { "elvenwand.nif", 29.0f }, { "imperialwand.nif", 30.3f },
				{ "dwarvenwand.nif", 23.5f },
			};
			const char* m = a_w ? a_w->GetModel() : nullptr;
			if (!m) return 0.0f;
			std::string low(m);
			std::transform(low.begin(), low.end(), low.begin(), [](unsigned char c) { return static_cast<char>(std::tolower(c)); });
			for (const auto& [name, y] : kTips) if (low.size() >= name.size() && low.compare(low.size() - name.size(), name.size(), name) == 0) return y;
			return 0.0f;
		}
		// any other wand in your right hand (the Carian Wand and the Wandering Star keep their own): the same blue orb at its
		// tip, breathing; brighter while you cast with it
		void TickOtherWands(float a_delta)
		{
			auto* p = RE::PlayerCharacter::GetSingleton();
			if (!p) return;
			auto* obj = p->GetEquippedObject(false);
			auto* w = obj ? obj->As<RE::TESObjectWEAP>() : nullptr;
			const auto* file = w ? w->GetFile(0) : nullptr;
			const bool ours = w && (w == CarianBlade() || (file && std::string_view(file->fileName) == gen::kPlugin));
			const float tip = ours ? 0.0f : OtherWandTipY(w);
			const bool inHand = tip != 0.0f && p->AsActorState()->IsWeaponDrawn();
			auto* c = inHand ? p->GetMagicCaster(RE::MagicSystem::CastingSource::kRightHand) : nullptr;
			const bool held = c && c->state.get() != RE::MagicCaster::State::kNone;
			WandOrb(2, tip, inHand, held, a_delta);
		}
	}
	void TickFast(float a_delta)
	{
		TickOtherWands(a_delta);
		for (int i = 0; i < 2; ++i) {
			auto& A = g_auras[i];
			if (A.wait) {
				auto* p = RE::PlayerCharacter::GetSingleton();
				auto* art = RE::TESDataHandler::GetSingleton()->LookupForm<RE::BGSArtObject>(A.id, gen::kPlugin);
				if (p && art) if (auto* pl = RE::ProcessLists::GetSingleton()) pl->ForEachModelEffect([&](RE::ModelReferenceEffect* e) {
					if (e && e->artObject == art && e->target.get().get() == p && !e->finished) {
						if (auto* o = e->artObject3D.get(); o && o != A.painted) PaintAuraModel(i, o, A.cls, A.tier), A.node = e->artObject3D, A.wait = false;
					}
					return RE::BSContainer::ForEachResult::kContinue;
				});
			}
			if (auto* o = A.node.get()) {
				const bool first = RE::PlayerCamera::GetSingleton() && RE::PlayerCamera::GetSingleton()->IsInFirstPerson();
				if (first != o->GetFlags().any(RE::NiAVObject::Flag::kHidden)) {
					if (first) o->GetFlags().set(RE::NiAVObject::Flag::kHidden);
					else o->GetFlags().reset(RE::NiAVObject::Flag::kHidden);
				}
			}
		}
		// every other spell you know (heroes and armies, tomes, other mods' spells): its cost on the same curve,
		// worked from its own first cost (kept, so it is never drawn in twice)
		if (static float costT = 0; (costT -= a_delta) <= 0) {
			costT = 2.0f;
			static std::unordered_map<RE::SpellItem*, float> base;
			if (auto* p = RE::PlayerCharacter::GetSingleton()) {
				for (auto* sp : p->GetActorRuntimeData().addedSpells) {
					if (!sp || sp->GetSpellType() != RE::MagicSystem::SpellType::kSpell || Arcana::IndexOf(sp) >= 0) continue;
					if (sp->GetCastingType() == RE::MagicSystem::CastingType::kConcentration) continue;  // (a stream's cost is a second's: already small)
					if (sp == WyrmSpell() || sp == TomeSpell()) continue;  // (the wonders: 100, as Noah set them)
					auto [it, fresh] = base.try_emplace(sp, 0.0f);
					if (fresh) it->second = sp->CalculateMagickaCost(nullptr);
					if (it->second <= 50.0f) continue;
					const int want = CapSpellCost(it->second);
					if (!sp->data.flags.all(RE::SpellItem::SpellFlag::kCostOverride) || sp->data.costOverride != want) {
						sp->data.costOverride = want;
						sp->data.flags.set(RE::SpellItem::SpellFlag::kCostOverride);
					}
				}
			}
		}

		TickSummons(a_delta);
		TickAlchemy(a_delta);
		TickWand(a_delta);
		TickWeaponTrail(a_delta);
		TickMagnus(a_delta);
		TickJavelin(a_delta);
		g_tomeCool = std::max(0.0f, g_tomeCool - a_delta);
		if (g_tomeHold > 0 && (g_tomeHold -= a_delta) <= 0) {
			for (auto& [idx, lv] : g_tomeHeld) Arcana::SetLevel(idx, lv);
			g_tomeHeld.clear();
		}
		g_bladeCool = std::max(0.0f, g_bladeCool - a_delta);
	}

	bool OnButton(const RE::ButtonEvent* a_b)
	{
		if (!g_open || !a_b || !a_b->IsDown()) return false;
		const auto code = a_b->GetIDCode();
		int sel = g_sel;
		if (a_b->GetDevice() == RE::INPUT_DEVICE::kKeyboard) {
			if (code >= 0x02 && code <= 0x05) { sel = static_cast<int>(code) - 0x02; g_sel = sel; Choose(sel); return true; }  // 1-4
			if (code == 0xCB || code == 0x1E) g_sel = (sel + 3) % 4;          // Left / A
			else if (code == 0xCD || code == 0x20) g_sel = (sel + 1) % 4;     // Right / D
			else if (code == 0x1C || code == 0x9C || code == 0x12) Choose(sel);  // Enter / E
			else if (code == 0x0E || code == 0x01) g_open = false;  // Backspace / Esc: back out (the first time too - Noah)
			return true;
		}
		if (a_b->GetDevice() == RE::INPUT_DEVICE::kGamepad) {
			if (code == 0x0004) g_sel = (sel + 3) % 4;       // D-pad left
			else if (code == 0x0008) g_sel = (sel + 1) % 4;  // D-pad right
			else if (code == 0x1000) Choose(sel);           // A
			else if (code == 0x2000) g_open = false;  // B
			return true;
		}
		if (a_b->GetDevice() == RE::INPUT_DEVICE::kMouse && code == 0) {
			Choose(sel);
			return true;
		}
		return false;
	}
	void Hover(int a_cls) { if (g_open && a_cls >= 0 && a_cls < 4) g_sel = a_cls; }
	bool MenuEats(RE::InputEvent* a_event)
	{
		if (!a_event || !a_event->AsButtonEvent()) return false;
		return g_open || std::chrono::steady_clock::now() - g_closedAt < std::chrono::milliseconds(350);
	}

	std::vector<std::uint8_t> State()
	{
		std::vector<std::uint8_t> v{ static_cast<std::uint8_t>(g_class.load() + 1) };
		v.push_back(static_cast<std::uint8_t>(coffer::kLadders));
		for (auto m : g_mastery) { v.push_back(static_cast<std::uint8_t>(m & 0xFF)); v.push_back(static_cast<std::uint8_t>(m >> 8)); }
		const int cur = g_class.load();
		for (int c = 0; c < 4; ++c) {
			std::vector<std::pair<int, int>> list = g_stash[c];
			if (c == cur) {
				list.clear();
				for (int i : Arcana::Carried()) list.push_back({ i, Arcana::Level(i) });
			}
			v.push_back(g_kit[c] ? 1 : 0);
			v.push_back(static_cast<std::uint8_t>(std::min<std::size_t>(list.size(), 255)));
			for (auto [i, lv] : list) {
				v.push_back(static_cast<std::uint8_t>(i));
				v.push_back(static_cast<std::uint8_t>(lv));
			}
		}
		v.push_back(0xA1);  // the wonder trials: per class [step][kills u16][cities u32]
		for (int c = 0; c < 4; ++c) {
			v.push_back(g_wStep[c]);
			v.push_back(static_cast<std::uint8_t>(g_wKills[c] & 0xFF)), v.push_back(static_cast<std::uint8_t>(g_wKills[c] >> 8));
			for (int b = 0; b < 4; ++b) v.push_back(static_cast<std::uint8_t>(g_wTowns[c] >> (8 * b)));
		}
		// (0xA2-0xA4, 0xA9: the old crossbows', bows' and Conjurer's Staff's records - no longer written; an older save's are read past)
		v.push_back(0xA5);  // each class's chest, slots and worn pieces: per class [chest u32][3 x (gun i16, clip i16, reserve i16, level u8)][n u8][n x u32]
		auto u32 = [&](std::uint32_t x) { for (int b = 0; b < 4; ++b) v.push_back(static_cast<std::uint8_t>(x >> (8 * b))); };
		auto i16 = [&](int x) { const auto u = static_cast<std::uint16_t>(static_cast<std::int16_t>(std::clamp(x, -32768, 32767))); v.push_back(static_cast<std::uint8_t>(u & 0xFF)), v.push_back(static_cast<std::uint8_t>(u >> 8)); };
		for (int c = 0; c < 4; ++c) {
			u32(g_chest[c]);
			for (auto& sl : g_slotStash[c]) i16(sl.gun), i16(sl.clip), i16(sl.reserve), v.push_back(static_cast<std::uint8_t>(sl.level));
			const auto n = std::min<std::size_t>(g_wornStash[c].size(), 255);
			v.push_back(static_cast<std::uint8_t>(n));
			for (std::size_t i = 0; i < n; ++i) u32(g_wornStash[c][i]);
		}
		v.push_back(0xA7);  // the guided first night's cards shown
		v.push_back(g_guide);
		v.push_back(0xA6);  // each class's blessings: per class [n u8][n x stacks u8]
		for (int c = 0; c < 4; ++c) {
			const auto n = std::min<std::size_t>(g_perkStash[c].size(), 255);
			v.push_back(static_cast<std::uint8_t>(n));
			for (std::size_t i = 0; i < n; ++i) v.push_back(g_perkStash[c][i]);
		}
		v.push_back(0xA8);  // each class's other altar spells: per class [n u8][n x u32]
		for (int c = 0; c < 4; ++c) {
			const auto n = std::min<std::size_t>(g_extra[c].size(), 255);
			v.push_back(static_cast<std::uint8_t>(n));
			for (std::size_t i = 0; i < n; ++i) u32(g_extra[c][i]);
		}
		v.push_back(0xAA);  // each class's other spells: per class [n u8][n x u32]
		for (int c = 0; c < 4; ++c) {
			const auto n = std::min<std::size_t>(g_spellStash[c].size(), 255);
			v.push_back(static_cast<std::uint8_t>(n));
			for (std::size_t i = 0; i < n; ++i) u32(g_spellStash[c][i]);
		}
		v.push_back(0xAB);  // each class's things held in the save (no chest): per class [n u16][n x (u32 form, i32 count)]
		for (int c = 0; c < 4; ++c) {
			const auto n = std::min<std::size_t>(g_held[c].size(), 65535);
			v.push_back(static_cast<std::uint8_t>(n & 0xFF)), v.push_back(static_cast<std::uint8_t>(n >> 8));
			for (std::size_t i = 0; i < n; ++i) u32(g_held[c][i].first), u32(static_cast<std::uint32_t>(g_held[c][i].second));
		}
		v.push_back(0xAC);  // the Belt Lantern given
		v.push_back(g_lanternGiven ? 1 : 0);
		return v;
	}
	void SetState(const std::vector<std::uint8_t>& a_v)
	{
		g_class = -1, g_kit.fill(false);
		g_wStep.fill(0), g_wKills.fill(0), g_wTowns.fill(0), g_lastHit.clear();
		for (auto& s : g_stash) s.clear();
		// (the audit: a new game kept the last game's chests, stashes and guide - its first class switch moved your gear
		// into an unrelated reference) all of it cleared before anything is read
		g_chest.fill(0), g_slotStash = {}, g_guide = 0;
		for (auto& w : g_wornStash) w.clear();
		for (auto& ps : g_perkStash) ps.clear();
		for (auto& e : g_extra) e.clear();
		for (auto& e : g_spellStash) e.clear();
		for (auto& e : g_held) e.clear();
		g_mergeDone = false;
		g_lanternGiven = false;
		if (a_v.empty()) return;
		g_class = static_cast<int>(a_v[0]) - 1;
		if (g_class < -1 || g_class > 3) g_class = -1;  // (the audit: a corrupt co-save indexed the four-class arrays)
		std::size_t k = 1;
		g_mastery.fill(0);
		if (k < a_v.size()) {
			const int nl = a_v[k++];
			for (int l = 0; l < nl && k + 1 < a_v.size() + 1 && k + 2 <= a_v.size(); ++l, k += 2) {
				if (l < coffer::kLadders) g_mastery[l] = static_cast<std::uint16_t>(a_v[k] | (a_v[k + 1] << 8));
			}
		}
		for (int c = 0; c < 4 && k + 1 < a_v.size() + 1; ++c) {
			if (k + 2 > a_v.size()) break;
			g_kit[c] = a_v[k] != 0;
			const int n = a_v[k + 1];
			k += 2;
			for (int j = 0; j < n && k + 1 < a_v.size() + 1; ++j, k += 2) {
				if (k + 2 > a_v.size()) break;
				if (c != g_class) g_stash[c].push_back({ a_v[k], a_v[k + 1] });
			}
		}
		if (k < a_v.size() && a_v[k] == 0xA1 && k + 1 + 4 * 7 <= a_v.size()) {
			++k;
			for (int c = 0; c < 4; ++c, k += 7) {
				g_wStep[c] = a_v[k];
				g_wKills[c] = static_cast<std::uint16_t>(a_v[k + 1] | (a_v[k + 2] << 8));
				g_wTowns[c] = a_v[k + 3] | (a_v[k + 4] << 8) | (a_v[k + 5] << 16) | (static_cast<std::uint32_t>(a_v[k + 6]) << 24);
			}
		}
		// (the old crossbows', bows' and Conjurer's Staff's records in an older save: read past)
		if (k < a_v.size() && a_v[k] == 0xA2 && k + 3 <= a_v.size()) k += 3;
		if (k + 1 < a_v.size() && a_v[k] == 0xA3) k += 2 + 2 * static_cast<std::size_t>(a_v[k + 1]);
		if (k + 1 < a_v.size() && a_v[k] == 0xA4) k += 2;
		g_chest.fill(0);
		for (auto& c : g_slotStash) c.fill({});
		for (auto& w : g_wornStash) w.clear();
		if (k < a_v.size() && a_v[k] == 0xA5) {
			++k;
			auto u32 = [&](std::uint32_t& x) { if (k + 4 > a_v.size()) return false; x = a_v[k] | (a_v[k + 1] << 8) | (a_v[k + 2] << 16) | (static_cast<std::uint32_t>(a_v[k + 3]) << 24); k += 4; return true; };
			auto i16 = [&](int& x) { if (k + 2 > a_v.size()) return false; x = static_cast<std::int16_t>(a_v[k] | (a_v[k + 1] << 8)); k += 2; return true; };
			for (int c = 0; c < 4; ++c) {
				std::uint32_t ch = 0;
				if (!u32(ch)) break;
				g_chest[c] = ResolveId(ch);
				bool ok = true;
				for (auto& sl : g_slotStash[c]) {
					ok = i16(sl.gun) && i16(sl.clip) && i16(sl.reserve) && k < a_v.size();
					if (!ok) break;
					sl.level = a_v[k++];
				}
				if (!ok || k >= a_v.size()) break;
				const int n = a_v[k++];
				for (int i = 0; i < n; ++i) {
					std::uint32_t id = 0;
					if (!u32(id)) break;
					if (const auto r = ResolveId(id)) g_wornStash[c].push_back(r);
				}
			}
		}
		for (auto& ps : g_perkStash) ps.clear();
		g_guide = 0;
		if (k + 1 < a_v.size() && a_v[k] == 0xA7) g_guide = a_v[k + 1], k += 2;
		if (k < a_v.size() && a_v[k] == 0xA6) {
			++k;
			for (int c = 0; c < 4 && k < a_v.size(); ++c) {
				const int n = a_v[k++];
				for (int i = 0; i < n && k < a_v.size(); ++i) g_perkStash[c].push_back(a_v[k++]);
			}
		}
		if (k < a_v.size() && a_v[k] == 0xA9) {
			++k;
			const int n = k < a_v.size() ? a_v[k++] : 0;
			for (int i = 0; i < n && k + 7 <= a_v.size(); ++i, k += 7) {
				// (an older save's crossbow reforges: read past)
			}
		}
		if (k < a_v.size() && a_v[k] == 0xA8) {
			++k;
			for (int c = 0; c < 4 && k < a_v.size(); ++c) {
				const int n = a_v[k++];
				for (int i = 0; i < n && k + 4 <= a_v.size(); ++i, k += 4) g_extra[c].push_back(static_cast<RE::FormID>(a_v[k] | (a_v[k + 1] << 8) | (a_v[k + 2] << 16) | (static_cast<std::uint32_t>(a_v[k + 3]) << 24)));
			}
		}
		auto rd32 = [&](std::size_t at) { return static_cast<std::uint32_t>(a_v[at] | (a_v[at + 1] << 8) | (a_v[at + 2] << 16) | (static_cast<std::uint32_t>(a_v[at + 3]) << 24)); };
		if (k < a_v.size() && a_v[k] == 0xAA) {
			++k;
			for (int c = 0; c < 4 && k < a_v.size(); ++c) {
				const int n = a_v[k++];
				for (int i = 0; i < n && k + 4 <= a_v.size(); ++i, k += 4) if (const auto r = ResolveId(rd32(k))) g_spellStash[c].push_back(r);
			}
		}
		if (k < a_v.size() && a_v[k] == 0xAB) {
			++k;
			for (int c = 0; c < 4 && k + 2 <= a_v.size(); ++c) {
				const int n = a_v[k] | (a_v[k + 1] << 8);
				k += 2;
				for (int i = 0; i < n && k + 8 <= a_v.size(); ++i, k += 8) if (const auto r = ResolveId(rd32(k))) g_held[c].push_back({ r, static_cast<std::int32_t>(rd32(k + 4)) });
			}
		}
		if (k + 1 < a_v.size() && a_v[k] == 0xAC) g_lanternGiven = a_v[k + 1] != 0, k += 2;
		if (g_wStep[coffer::kSummoner] > kWonderSteps) TuneWyrm();
		logger::info("classes: loaded ({})", Name(g_class));
	}
	void Revert()
	{
		SetState({});
		g_open = false, g_mastery.fill(0);
		g_summonMarks.clear(), g_pendingSummon.clear(), g_ownSummons.clear(), g_thralls.clear(), g_pendingThrall.clear(), g_lastBlade.clear(), g_powerHit.clear();
	}

	void GiveGear(RE::TESForm* a_form, int a_count, bool a_equip)
	{
		if (auto* p = RE::PlayerCharacter::GetSingleton(); p && a_form) GiveItem(p, a_form, a_count, a_equip);
	}
	void LearnSpell(RE::SpellItem* a_sp) { Learn(a_sp); }
	// (Noah, Dec 18: the Necromancer's signature "Raise the fallen", his picks "10%, doesn't count toward the cap", "Violet eyes + mist")
	// one of the night's dead you kill may rise on your side for 15 s - Skyrim's own reanimated look on it: ReanimateFXShader's violet
	// film and ReanimateTargetFX's violet eyes and wisps
	namespace {
		void RisenLook(RE::Actor* a_a, float a_secs)
		{
			if (!a_a) return;
			if (auto* fx = RE::TESForm::LookupByID<RE::TESEffectShader>(0x00075272)) a_a->ApplyEffectShader(fx, a_secs);
			if (auto* art = RE::TESForm::LookupByID<RE::BGSArtObject>(0x00075271)) a_a->ApplyArtObject(art, a_secs);
		}
		void RaiseFallen(RE::Actor* a_dying)
		{
			if (!a_dying || g_class.load() != coffer::kSummoner || !Director::IsRoundUndead(a_dying) || Director::IsBoss(a_dying)) return;
			if (std::uniform_real_distribution<float>(0.0f, 1.0f)(g_summonRng) >= 0.10f) return;
			g_pendingThrall.push_back({ a_dying->GetHandle(), 0.6f, -1 });
			static int told = 0;
			if (told++ < 10) logger::info("necromancer: Raise the fallen - {} will rise", a_dying->GetName());
		}
	}
	void QueueThrall(RE::Actor* a_struck, int a_level)
	{
		if (a_struck && Director::IsRoundUndead(a_struck) && !Director::IsBoss(a_struck)) g_pendingThrall.push_back({ a_struck->GetHandle(), 0.6f, a_level });
	}
	bool KitGiven(int a_cls) { return a_cls >= 0 && a_cls < 4 && g_kit[a_cls]; }
	namespace { void SoulLook(RE::Actor* a_w, float a_secs); }
	// (Nov 27: the Tablet's Soulrender and Lil' Atronach) an ally raised for a while from a base record - a spirit: the Soulcaller's
	// blue ghost glow on it and its body faded
	RE::TESNPC* RealBase(RE::Actor* a_a)
	{
		auto* base = a_a ? a_a->GetActorBase() : nullptr;
		if (base && base->IsDynamicForm()) {   // (a temporary base made for one placed body: its real record, never that one)
			base = nullptr;
			if (auto* lc = a_a->extraList.GetByType<RE::ExtraLeveledCreature>()) {
				for (auto* b : { lc->originalBase, lc->templateBase }) if (auto* n = b ? b->As<RE::TESNPC>() : nullptr; n && !n->IsDynamicForm()) { base = n; break; }
			}
		}
		return base;
	}
	RE::Actor* RaiseFor(RE::TESNPC* a_base, const RE::NiPoint3& a_at, float a_seconds, float a_health, int a_cap, bool a_spirit)
	{
		auto* p = RE::PlayerCharacter::GetSingleton();
		auto* a = RaiseAlly(p, a_base, a_at, a_seconds, a_health, a_cap);
		if (a && a_spirit) SoulLook(a, a_seconds), a->SetAlpha(0.55f);
		return a;
	}
	// ---- (Noah: "remove everything from the Ranger class ... and replace it with the Alchemist class") the Alchemist ----
	// Its flasks are hand spells: each cast lobs a tumbling flask (our projectile, carrying nothing) along where you aim, a
	// little up so it arcs; where it comes down - a body, the ground, a wall - it bursts (FlaskBurst). The damage is the class
	// spells' one curve; Tier I leaves a pool of it a few seconds, Tier II splits it into three, Legendary a far greater
	// blast. The Philosopher's Flask (the class's wonder) hangs a cloud of molten gold where it shatters (TickGoldClouds)
	RE::TESBoundObject* FlaskItem(int a_el)
	{
		if (a_el < 0 || a_el >= static_cast<int>(gen::kFlaskItem.size())) return nullptr;
		auto* f = RE::TESDataHandler::GetSingleton()->LookupForm(gen::kFlaskItem[a_el], gen::kPlugin);
		return f ? f->As<RE::TESBoundObject>() : nullptr;
	}
	void GiveFlask(int a_el)
	{
		auto* p = RE::PlayerCharacter::GetSingleton();
		auto* it = FlaskItem(a_el);
		if (!p || !it || p->GetItemCount(it) > 0) return;
		Forms::Give(p, it, 1);
		logger::info("classes: {} in your pack", it->GetName());
	}
	RE::TESObjectWEAP* AlchemistKnife()
	{
		auto* f = RE::TESDataHandler::GetSingleton()->LookupForm(gen::kAlchKnife, gen::kPlugin);
		return f ? f->As<RE::TESObjectWEAP>() : nullptr;
	}
	// (Noah: "the new weapons in the classes" - the Summoner a quarterstaff, the Spellsword a katana, each a better material with
	// each tier) a class weapon takes on an Animated Armoury weapon's whole look and feel: its models, how it's held and swung
	// (the animation family its keywords call up), its reach and speed, its sounds - our record, our powers
	bool AdoptLook(RE::TESObjectWEAP* a_w, const RE::TESObjectWEAP* a_s)
	{
		if (!a_w || !a_s) return false;
		const bool changed = std::string_view(a_w->GetModel()) != std::string_view(a_s->GetModel());
		a_w->SetModel(a_s->GetModel());
		a_w->firstPersonModelObject = a_s->firstPersonModelObject;
		a_w->weaponData.animationType = a_s->weaponData.animationType;
		FitSkill(a_w);
		a_w->weaponData.reach = a_s->weaponData.reach;
		a_w->weaponData.speed = a_s->weaponData.speed;
		a_w->SetEquipSlot(a_s->GetEquipSlot());
		a_w->attackSound = a_s->attackSound, a_w->attackSound2D = a_s->attackSound2D, a_w->attackLoopSound = a_s->attackLoopSound;
		a_w->attackFailSound = a_s->attackFailSound, a_w->idleSound = a_s->idleSound, a_w->equipSound = a_s->equipSound;
		a_w->unequipSound = a_s->unequipSound, a_w->impactDataSet = a_s->impactDataSet;
		for (std::uint32_t i = 0; i < a_s->numKeywords; ++i) {
			auto* k = a_s->keywords[i];
			if (!k || a_w->HasKeyword(k)) continue;
			const std::string_view ed(k->GetFormEditorID() ? k->GetFormEditorID() : "");
			auto* file = k->GetFile(0);
			if ((file && std::string_view(file->GetFilename()) == "NewArmoury.esp") || ed.starts_with("WeapType")) a_w->AddKeyword(k);
		}
		return changed;
	}
	// (Noah: "the dragon slayer swords gold color animations aren't visible ... change this weapon to ... the glass katana" -
	// "Yes, one-handed katana") the Dragon Slayer wears Animated Armoury's Glass Katana: its model, swings and reach; its gold
	// dragonfire looks and powers its own
	void SlayerLook()
	{
		auto* w = Slayer();
		// (Noah, 2026-11-11: "the dragon bone katana") Animated Armoury's Dragonbone Katana
		auto* f = Lookup(0x34473D, "NewArmoury.esp");
		auto* s = f ? f->As<RE::TESObjectWEAP>() : nullptr;
		if (!w || !s) { logger::warn("classes: the Dragon Slayer's katana look not found (Animated Armoury's Dragonbone Katana)"); return; }
		// (Noah, 2026-11-21: "I think the dragonslayer sword is supposed to be a 2 hand weapon by the looks of it can you make it a 2
		// hand weapon") no katana's look taken any more: our own record as it is - a greatsword, two hands, carried on the back -
		// with our dragonbone sword (tools/dragonslayer.py)
		(void)s;
		logger::info("classes: the Dragon Slayer is our own two-handed dragonbone sword");
	}
	// (Noah, 2026-11-19: the Reliquary's Dragon Slayer "is still the old katana") the model the Dragon Slayer wears now, for its display
	const char* SlayerModel()
	{
		auto* w = Slayer();
		return w && w->GetModel() && *w->GetModel() ? w->GetModel() : nullptr;
	}
	// a weapon made a scythe: a model of Battle Scythe's, held and swung two-handed as a battleaxe, with our scythe keyword (the
	// MCO scythe moveset's); any whip's keywords Animated Armoury left on it taken off
	bool ScytheLook(RE::TESObjectWEAP* a_w, const char* a_model)
	{
		if (!a_w || !a_model) return false;
		const bool changed = std::string_view(a_w->GetModel()) != std::string_view(a_model);
		a_w->SetModel(a_model);
		// (Noah: "The scythes still don't have an inventory model") the item menu shows a weapon by its first-person model: the
		// same model's own STAT (sheets: 1st_scythe_*), never none
		for (const auto& [m, id] : gen::kScytheFirst) {
			if (_stricmp(std::string(m).c_str(), a_model) == 0) {
				if (auto* st = Forms::Ours(id) ? Forms::Ours(id)->As<RE::TESObjectSTAT>() : nullptr) a_w->firstPersonModelObject = st;
				break;
			}
		}
		a_w->weaponData.animationType = RE::WEAPON_TYPE::kTwoHandSword;   // (Dec 16, his: "I also want the scythes in my game to use the greatsword moveset")
		a_w->weaponData.reach = 1.4f, a_w->weaponData.speed = 0.8f;
		FitSkill(a_w);
		if (auto* both = RE::TESForm::LookupByID<RE::BGSEquipSlot>(0x013F45)) a_w->SetEquipSlot(both);
		std::vector<RE::BGSKeyword*> drop;
		for (std::uint32_t i = 0; i < a_w->numKeywords; ++i) {
			auto* k = a_w->keywords[i];
			if (!k) continue;
			auto* file = k->GetFile(0);
			const std::string_view ed(k->GetFormEditorID() ? k->GetFormEditorID() : "");
			if ((file && std::string_view(file->GetFilename()) == "NewArmoury.esp") || (ed.starts_with("WeapType") && ed != "WeapTypeGreatsword")) drop.push_back(k);
		}
		if (!drop.empty()) a_w->RemoveKeywords(drop);
		if (auto* k = RE::TESForm::LookupByID<RE::BGSKeyword>(0x06D931); k && !a_w->HasKeyword(k)) a_w->AddKeyword(k);   // WeapTypeGreatsword
		if (auto* k = RE::TESDataHandler::GetSingleton()->LookupForm<RE::BGSKeyword>(gen::kScytheKeyword, gen::kPlugin); k && !a_w->HasKeyword(k)) a_w->AddKeyword(k);
		if (auto* ref = RE::TESForm::LookupByID<RE::TESObjectWEAP>(0x0001359D); ref && ref->weaponData.animationType == RE::WEAPON_TYPE::kTwoHandSword) {   // (the Iron Greatsword's swings' sounds)
			a_w->attackSound = ref->attackSound, a_w->attackSound2D = ref->attackSound2D, a_w->attackFailSound = ref->attackFailSound;
			a_w->equipSound = ref->equipSound, a_w->unequipSound = ref->unequipSound, a_w->impactDataSet = ref->impactDataSet;
		}
		return changed;
	}
	// (Noah, Nov 28: "I also want all the models for our weapons to be made from us so we can drop those mods") our own model
	// (tools/classweapons.py, from Skyrim's own weapons) and its first-person STAT; a_kin - the mod's weapon it replaces, while
	// that mod is still installed - lends its swings, reach, sounds and moveset keyword. Without it the weapon swings as
	// Skyrim's own of its kind
	bool OurLook(RE::TESObjectWEAP* a_w, const char* a_model, std::uint32_t a_first, RE::TESObjectWEAP* a_kin, RE::WEAPON_TYPE a_type, bool a_twoHands)
	{
		if (!a_w || !a_model) return false;
		bool changed = std::string_view(a_w->GetModel()) != std::string_view(a_model);
		if (a_kin) AdoptLook(a_w, a_kin);
		else {
			changed |= a_w->weaponData.animationType != a_type;
			a_w->weaponData.animationType = a_type;
			FitSkill(a_w);
			if (a_twoHands) { if (auto* both = RE::TESForm::LookupByID<RE::BGSEquipSlot>(0x013F45)) a_w->SetEquipSlot(both); }
		}
		a_w->SetModel(a_model);
		if (auto* f = Forms::Ours(a_first); f && f->As<RE::TESObjectSTAT>()) a_w->firstPersonModelObject = f->As<RE::TESObjectSTAT>();
		return changed;
	}
	// (Noah: "for the quarter staffs, wands, whips, and Rapier make it steel/iron, ebony, daedric, dragon bone for ascent
	// upgrades") Base and Tier I steel or iron, Tier II ebony, Tier III daedric, Ascended dragonbone
	bool AdoptTierLook(RE::TESObjectWEAP* a_w, int a_tier)
	{
		struct Src { const char* plugin; std::uint32_t id[4]; };
		static constexpr Src kQStaff{ "NewArmoury.esp", { 0x18B760, 0x18B75B, 0x18B757, 0x18B763 } };   // the Summoner's quarterstaff
		static constexpr Src kWhip{ "NewArmoury.esp", { 0x31BDDE, 0x31BDE4, 0x31BDE5, 0x31BDE6 } };     // the Alchemist's whip
		static constexpr Src kRapier{ "NewArmoury.esp", { 0x019D0D, 0x019D12, 0x019D13, 0x01EE23 } };   // the Spellsword's rapier
		const int c = SwordClass(a_w);
		// (Noah: "for the wands make it Steel starting, Stalhrim for tier 1, Glass tier 2, ebony tier 3, and daedric ascend")
		if (c == 1) {
			// (Noah, 2026-11-24: "Ascended just makes it do more damage. It shouldn't change the way the sword looks" - "Tier III gets
			// the last") Steel, Stalhrim, Glass, then the Daedric wand from Tier III on; the Ebony wand is no longer worn
			// (Noah, Nov 27 workshop: "one model per class weapon" - his pick, the Glass wand, at every tier; the tiers change its look only)
			static constexpr std::uint32_t kWand[5] = { 0x000816, 0x000816, 0x000816, 0x000816, 0x000816 };   // (Nov 27 final: his pick changed to the Daedric wand)
			// (Noah, Nov 28: our own models) the Daedric wand ours now (Fulcimentum's swings and sounds lent while it is installed)
			auto* f = Lookup(kWand[std::clamp(a_tier, 0, 4)], "Fulcimentum - More Staves and Wands of Skyrim.esp");
			auto* s = f ? f->As<RE::TESObjectWEAP>() : nullptr;
			const bool changed = OurLook(a_w, "CurseOfAlduin\\classweap\\wand.nif", gen::kCwFirstWand, s, RE::WEAPON_TYPE::kStaff, false);
			if (changed) logger::info("classes: the {} takes our Daedric wand", a_w->GetName());
			return changed;
		}
		// (Noah: the whip out, a scythe in - "Forsworn -> Falmer -> Dwarven -> Glass -> Dragon Priest") Battle Scythe's models, read
		// from the install, swung with the MCO scythe moveset (its DAR folders ask for our scythe keyword)
		if (c == 2) {
			// (Noah: "all scythes should be smaller" - 60%: tools/scythes.sh makes them on your machine from your own Battle Scythe)
			// (Noah, 2026-11-24: Ascended keeps Tier III's look - "Tier III gets the last") Forsworn, Falmer, Dwarven, then the Dragon
			// Priest's scythe from Tier III on; the Glass scythe is no longer worn
			// (Noah, Nov 27 workshop: one model - his pick, the Dragon Priest scythe - at every tier)
			// (Noah, Dec 7: the scythe dropped - "it doesn't really match the class's color" - for the Herbalist's Sickle, from his
			// picture, "a one-handed weapon"; his picks: a war axe's length and swings) one model at every tier
			(void)a_tier;
			// (Noah, Dec 9, 21:51: "change the sickle combat moveset to a single handed sword"; 23:48: "change the combat moves to a mace
			// for the sickle please the one handed sword animations dont look right") swung as a mace
			// (Noah, Dec 14, C1: his pick "Sword swings + sheath") a one-handed sword again: its swings, its draw and its sheath at the hip
			const bool changed = OurLook(a_w, "CurseOfAlduin\\classweap\\sickle.nif", gen::kCwFirstSickle, nullptr, RE::WEAPON_TYPE::kOneHandSword, false);
			// (Noah, Dec 9, 23:16: "The sickle and the spells should be able to be wielded on left or right hand") either hand
			if (auto* either = RE::TESForm::LookupByID<RE::BGSEquipSlot>(0x013F44)) a_w->SetEquipSlot(either);
			a_w->weaponData.reach = 1.0f, a_w->weaponData.speed = 1.0f;
			if (auto* k = RE::TESForm::LookupByID<RE::BGSKeyword>(0x01E790); k && a_w->HasKeyword(k)) a_w->RemoveKeyword(k);   // (no longer a war axe)
			if (auto* k = RE::TESForm::LookupByID<RE::BGSKeyword>(0x01E714); k && a_w->HasKeyword(k)) a_w->RemoveKeyword(k);   // (no longer a mace)
			if (auto* k = RE::TESForm::LookupByID<RE::BGSKeyword>(0x01E711); k && !a_w->HasKeyword(k)) a_w->AddKeyword(k);   // WeapTypeSword
			// (Noah: "It currently looks like daggers and move my opposite hand with it as if I'm holding 2 blades") the flasks were dagger
			// records, so a flask in the other hand made the game swing both hands as a pair; they are staves now - held, never swung
			for (int el = 0; el < 6; ++el) if (auto* fw = FlaskItem(el) ? FlaskItem(el)->As<RE::TESObjectWEAP>() : nullptr) fw->weaponData.animationType = RE::WEAPON_TYPE::kStaff;
			if (auto* ref = RE::TESForm::LookupByID<RE::TESObjectWEAP>(0x00012EB7); ref && ref->weaponData.animationType == RE::WEAPON_TYPE::kOneHandSword) {   // (the Iron Sword's sounds)
				a_w->attackSound = ref->attackSound, a_w->attackSound2D = ref->attackSound2D, a_w->attackFailSound = ref->attackFailSound;
				a_w->equipSound = ref->equipSound, a_w->unequipSound = ref->unequipSound, a_w->impactDataSet = ref->impactDataSet;
			}
			if (changed) logger::info("classes: the {} takes the Herbalist's Sickle", a_w->GetName());
			return changed;
		}
		(void)kWhip;
		// (Noah, Dec 13: the Summoner becomes the Necromancer - its scythe from his picture, approved: "Two hands, battleaxe swings") one
		// model at every tier (tools/outlineweapon.py gamenecro: classweap/staff.nif), swung as a battleaxe with the Iron Battleaxe's sounds
		if (c == 0) {
			(void)a_tier; (void)kQStaff;
			const bool changed = OurLook(a_w, "CurseOfAlduin\\classweap\\staff.nif", gen::kCwFirstStaff, nullptr, RE::WEAPON_TYPE::kTwoHandSword, true);   // (Dec 16, his pick: the greatsword moveset)
			if (auto* both = RE::TESForm::LookupByID<RE::BGSEquipSlot>(0x013F45)) a_w->SetEquipSlot(both);
			a_w->weaponData.reach = 1.3f, a_w->weaponData.speed = 0.75f;
			for (const std::uint32_t k : { 0x01E711u, 0x06D932u, 0x06D930u, 0x01E716u, 0x01E714u }) if (auto* kw = RE::TESForm::LookupByID<RE::BGSKeyword>(k); kw && a_w->HasKeyword(kw)) a_w->RemoveKeyword(kw);
			if (auto* k = RE::TESForm::LookupByID<RE::BGSKeyword>(0x06D931); k && !a_w->HasKeyword(k)) a_w->AddKeyword(k);   // WeapTypeGreatsword
			if (auto* ref = RE::TESForm::LookupByID<RE::TESObjectWEAP>(0x0001359D); ref && ref->weaponData.animationType == RE::WEAPON_TYPE::kTwoHandSword) {   // (the Iron Greatsword's sounds)
				a_w->attackSound = ref->attackSound, a_w->attackSound2D = ref->attackSound2D, a_w->attackFailSound = ref->attackFailSound;
				a_w->equipSound = ref->equipSound, a_w->unequipSound = ref->unequipSound, a_w->impactDataSet = ref->impactDataSet;
			}
			a_w->fullName = "Necromancer's Scythe";
			if (changed) logger::info("classes: the {} takes the Necromancer's scythe", a_w->GetName());
			return changed;
		}
		(void)kRapier;
		// (Noah, Dec 22: the Doomcaller's sword, "the level of quality I've been looking for") one model at every tier (tools/doomsword.py), swung as a
		// greatsword with the Iron Greatsword's sounds
		if (c != 3) return false;
		const bool changed = OurLook(a_w, "CurseOfAlduin\\classweap\\doomblade.nif", gen::kCwFirstRapier, nullptr, RE::WEAPON_TYPE::kTwoHandSword, true);
		if (auto* both = RE::TESForm::LookupByID<RE::BGSEquipSlot>(0x013F45)) a_w->SetEquipSlot(both);
		a_w->weaponData.reach = 1.3f, a_w->weaponData.speed = 0.85f;
		for (const std::uint32_t k : { 0x01E711u, 0x06D932u, 0x06D930u, 0x01E716u, 0x01E714u, 0x01E713u }) if (auto* kw = RE::TESForm::LookupByID<RE::BGSKeyword>(k); kw && a_w->HasKeyword(kw)) a_w->RemoveKeyword(kw);
		if (auto* k = RE::TESForm::LookupByID<RE::BGSKeyword>(0x06D931); k && !a_w->HasKeyword(k)) a_w->AddKeyword(k);   // WeapTypeGreatsword
		if (auto* ref = RE::TESForm::LookupByID<RE::TESObjectWEAP>(0x0001359D); ref && ref->weaponData.animationType == RE::WEAPON_TYPE::kTwoHandSword) {   // (the Iron Greatsword's sounds)
			a_w->attackSound = ref->attackSound, a_w->attackSound2D = ref->attackSound2D, a_w->attackFailSound = ref->attackFailSound;
			a_w->equipSound = ref->equipSound, a_w->unequipSound = ref->unequipSound, a_w->impactDataSet = ref->impactDataSet;
		}
		if (changed) logger::info("classes: the {} takes the Doomcaller's sword", a_w->GetName());
		return changed;
	}
	// (Animated Armoury's whips swing their own chain by a variable its script sets on equipping - ours carry no script, so
	// it's set here, through the same Papyrus call)
	void WhipEquipped(RE::Actor* a_a, bool a_left)
	{
		auto* vm = RE::BSScript::Internal::VirtualMachine::GetSingleton();
		if (!vm || !a_a) return;
		auto* policy = vm->GetObjectHandlePolicy();
		const auto h = policy ? policy->GetHandleForObject(RE::Actor::FORMTYPE, a_a) : 0;
		if (!h) return;
		RE::BSTSmartPointer<RE::BSScript::IStackCallbackFunctor> cb;
		auto* args = RE::MakeFunctionArguments(std::string(a_left ? "EqpInLeft" : "EqpInRight"), 1.0f);
		vm->DispatchMethodCall(h, "Actor", "SetSubGraphFloatVariable", args, cb);
	}

	namespace
	{
		int g_lastFlaskEl = 0;  // the last flask thrown
		constexpr int kFlaskBurst[7] = { 0, 1, 2, 7, 10, 5, 8 };   // (Holy Water: its own golden light - Gun::ElemBurst 10)  // a flask's burst look (Gun::ElemBurst): fire frost shock poison sun blood gold
		struct FlaskShot { RE::ProjectileHandle h; int el = 0, tier = 0; RE::NiPoint3 last; bool seen = false, child = false; float life = 0; };
		std::vector<FlaskShot> g_flasks;
		struct GoldCloud { RE::NiPoint3 at; float left = 0, tick = 0, radius = 450, puff = 0; bool legend = false; std::unordered_set<RE::FormID> gilded; };
		std::vector<GoldCloud> g_gold;
		std::unordered_map<RE::FormID, std::chrono::steady_clock::time_point> g_gildedUntil;   // (the Philosopher's Flask's statues: until when)
		// (Noah, the flasks redone: Tier I "Bigger burst radius" - half again as far)
		float FlaskRadius(int a_tier) { return 230.0f * (a_tier >= 1 ? 1.5f : 1.0f) * (Kit::ArmourTier(coffer::kAlchemist) >= 2 ? 1.2f : 1.0f) * Perks::FlaskRadiusMult(); }
		// (Dec 6, one damage scale) a flask's burst like a heavy blow on the night its tier opens - most of one of the dead, all of it
		// with the burn after - over everything it catches
		float FlaskShare(int a_tier) { return 0.75f * TierPace(a_tier) * (0.7f + 0.3f * Arcana::Power()); }
		void FlaskBurst(const FlaskShot& f, const RE::NiPoint3& a_at);
#include "Flasks.inl"
#include "AlchSpells.inl"
#include "DestSpells.inl"   // (Dec 11: the Battle-mage's six spells)
#include "DoomShouts.inl"   // (Dec 22: the Doomcaller's six shouts and its sword)
#include "NecroSummons.inl"   // (Dec 15: the Necromancer's six undead)
		// (Dec 9, the new bottles: tools/flaskvessels.py) the thrown one at its tier, tumbling end over end; the Flask Lock Pistol's its own
		std::string FlaskModel(int a_el, int a_tier)
		{
			if (a_el >= 0 && a_el < 6) return fmt::format("CurseOfAlduin\\alchemist\\flask_{}_t{}.nif", kFlaskKey[a_el], std::clamp(a_tier, 0, 3));
			return "CurseOfAlduin\\alchemist\\flask_philosopher.nif";
		}
		void LaunchFlask(int a_el, int a_tier, const RE::NiPoint3& a_from, const RE::NiPoint3& a_vel, bool a_child)
		{
			static constexpr const char* kModel[7] = { "fire", "frost", "shock", "poison", "sun", "blood", "philosopher" };
			FlaskShot shot{ {}, a_el, a_tier, a_from, false, a_child, 0.0f };
			// (Noah: "flasks are thrown faster and straighter so it's easier to land them on enemies") a flatter, quicker flight: a
			// thrown flask falls at half the pull a stone would (a chain-reaction's child keeps the old arc)
			(void)kModel;
			Gun::Lob(FlaskModel(a_el, a_tier), a_from, a_vel, a_child ? 0.7f : 1.0f,
				[shot](const RE::NiPoint3& at) { FlaskBurst(shot, at); }, 10.0f, a_child ? 900.0f : 450.0f);   // (Noah, Dec 9: "make the potion spin in the air")
		}
		void LaunchFlaskAimed(int a_el, int a_tier, const RE::NiPoint3& a_from, const RE::NiPoint3& a_vel)
		{
			static constexpr const char* kModel[7] = { "fire", "frost", "shock", "poison", "sun", "blood", "philosopher" };
			FlaskShot shot{ {}, a_el, a_tier, a_from, false, false, 0.0f };
			// (spinning end over end along its arc, as a stone's pull brings it down where the aim showed)
			(void)kModel;
			Gun::Lob(FlaskModel(a_el, a_tier), a_from, a_vel, 1.0f,
				[shot](const RE::NiPoint3& at) { FlaskBurst(shot, at); }, 10.0f, 900.0f);
		}
		void FlaskBlast(int a_el, int a_tier, const RE::NiPoint3& a_at, float a_size, float a_share, float a_radius)
		{
			// (the element's own spell blast: Skyrim's explosion for it - FxBlast below - or, for Holy Water, the effects map's sun)
			// (Noah: flasks "way too big ... take up my whole screen"; "Burst only, no pool") the element's own spell impact (fxmap.ini
			// burst_*): small by make - a whole Skyrim explosion keeps its flames' size however it's scaled
			// (Noah, Nov 27 final - the flasks: "the explosion size for the flasks needs to be much less its a bit overwhelming";
			// his pick, the Ring impact at 50%) the element's burst at half its old size, and a low ring of it running out along the
			// ground to the edge of what it catches
			// (Noah, Nov 27 test: "the fire flask explosion is way too big ... the flasks visual effects needs to be the same size as the area
			// of damage being dealt"; the bursts flickered, showed only from some angles and paused every 3 s) his pick as the preview plays
			// it - the Ring (burst: nova) in the flask's element, baked (tools/fxbake.py) - its ring running out exactly to the edge of what
			// the flask catches, facing you from every side, once from its start
			// (Noah, Dec 6: "all the flasks have the same explosion visual. The only thing that changes is the color ... make it more
			// elemental and hyper-realistic" - his pick: Skyrim's own spell explosions) each element's own: Fireball's blast, the frost
			// burst, the lightning rune's crackle (with bolts), the poison cloud, the sun's light, the dark - sized to what it catches
			{
				static constexpr const char* kBlast[7] = { "fireball", "frost", "runeshock", "poisongas", "light", "dark", "lightmassive" };
				(void)a_size, (void)kFlaskBurst;
				const float sc = std::clamp(std::max(60.0f, a_radius) / 330.0f * 0.62f, 0.3f, 0.7f);
				Gun::FxBlastSized(kBlast[std::clamp(a_el, 0, 6)], a_at + RE::NiPoint3{ 0, 0, 10.0f }, sc);
				if (a_el == 2) {   // (lightning: a bolt down onto it and two thrown out along the ground)
					Gun::LightningArc(a_at + RE::NiPoint3{ 0, 0, 900.0f }, a_at + RE::NiPoint3{ 0, 0, 8.0f }, 0.0f);
					for (int i = 0; i < 2; ++i) {
						static std::mt19937 rng{ std::random_device{}() };
						const float an = std::uniform_real_distribution<float>(0.0f, 6.2832f)(rng), r = std::max(80.0f, a_radius) * 0.8f;
						Gun::LightningArc(a_at + RE::NiPoint3{ 0, 0, 30.0f }, a_at + RE::NiPoint3{ r * std::cos(an), r * std::sin(an), 5.0f }, 0.05f + 0.1f * i);
					}
				}
			}
			// (Noah: "each flask to have its own impact sound effect, depending on the element") the bottle breaking and its element
			// let loose (tools/alchsfx.py hits)
			// (Noah: "they sound really toony - use the spell sound effect that the potion is casting ... with a cork sound effect
			// on impact ... as hyper realistic as possible") Skyrim's own: the element's spell striking (its explosion's sound),
			// the glass of the bottle, and a cork's pop
			static constexpr const char* kSpellSnd[7] = { "fireball", "frost", "runeshock", "poisongas", "light", "bloodplague", "lightmassive" };
			Gun::BlastSound(kSpellSnd[std::clamp(a_el, 0, 6)], a_at, 1.0f);
			// (Noah: "the impact sound fx sounds like drinking a potion ... the impact a glass breaking sound with the element of the
			// flask ... fire impact should sound like flames the duration of the effect and the glass break on impact") no potion's
			// cork or gulp: the glass shattering (Skyrim's oil-lamp trap breaking), the element's own strike, and a fire flask's
			// flames crackling on where it burns for as long as its fire lasts
			Audio::Mine(gen::Sound::alch_glass, a_at, Picks::kWeaponVol);   // (Noah: "Flasks at 20% too")
			if (a_el == 0) {
				static std::uint64_t n = 0;
				const std::uint64_t key = 0xF1A5C000ull + (n++ % 64);
				Audio::LoopAt(key, gen::Sound::alch_fireloop, a_at, 0.85f * Picks::kWeaponVol);
				Tasks::Later(3.0f, [key]() { Audio::LoopStop(key, 700); });
			}
			logger::info("alchemist: a flask breaks - glass, Skyrim's {} sound{}", kSpellSnd[std::clamp(a_el, 0, 6)], a_el == 0 ? ", its flames for 3 s" : "");
			static constexpr const char* kVanilla[6] = { "fireball", "frost", "runeshock", "poisongas", "", "bloodplague" };
			(void)kVanilla;
			auto* p = RE::PlayerCharacter::GetSingleton();
			const auto caught = NearFoes(a_at, a_radius, 16);
			if (g_flaskMark.size() > 400) g_flaskMark.clear();
			for (auto* f : caught) g_flaskMark[f->GetFormID()] = std::chrono::steady_clock::now();
			const float share = a_share * (a_el == 4 ? 1.25f : 1.0f);  // (Holy Water: the dead burn in it)
			Gun::AreaHurt(a_at, a_radius, share, "");
			if (!p || caught.empty()) return;
			auto* av = p->AsActorValueOwner();
			if (false && a_el == 5) av->RestoreActorValue(RE::ActorValue::kHealth, av->GetPermanentActorValue(RE::ActorValue::kHealth) * std::min(0.06f, 0.012f * static_cast<float>(caught.size())));  // (Bloodbloom: what it drains comes back)
			if (Kit::ArmourTier(coffer::kAlchemist) >= 3) {  // (the Drifter's set, Tier III: flask kills heal you)
				std::vector<RE::ActorHandle> hs;
				for (auto* f : caught) hs.push_back(f->GetHandle());
				Tasks::Later(0.25f, [hs]() {
					auto* pl = RE::PlayerCharacter::GetSingleton();
					if (!pl) return;
					int dead = 0;
					for (auto& h : hs) if (auto a = h.get(); a && a->IsDead()) ++dead;
					if (dead) pl->AsActorValueOwner()->RestoreActorValue(RE::ActorValue::kHealth, pl->AsActorValueOwner()->GetPermanentActorValue(RE::ActorValue::kHealth) * std::min(0.1f, 0.02f * static_cast<float>(dead)));
				});
			}
		}
		// (Noah: "the alchemist's mace ... a shadow flame mace") its blows themselves do nothing more - its swings carry it
		// (MaceSwing, below): every swing from Tier I, contact or not
		void MaceHit(RE::PlayerCharacter*, RE::Actor*, bool) {}
		// Shadowflame: the fire's burn, at twice its damage - violet fire clinging to the one it's on. Caught again, it's
		// renewed, never stacked
		// (Noah: "swinging the mace, the fire effects should look like real fire that is purple") Skyrim's own purple fire
		// (Nocturnal's, from the game's files), set burning a moment where it's wanted
		struct Shadowflame { RE::ActorHandle who; float left = 0, tick = 0; bool acid = false; };
		std::vector<Shadowflame> g_shadow;
		constexpr float kShadowSeconds = 4.0f;   // (Noah, Dec 14, 02:29: "make Shadow Flame also last 4 seconds")   // (Noah, Dec 7: "the Shadowflame debuff which damages them for 2s and does 2x damage than the normal fire debuff"; was 5 s)
		bool g_shadowChain = false;               // the Shadowflame Whip's Tier III: the burning dead explode (set by TickSwords)
		int  g_shadowTier = 1;
		// (Noah: "it should set enemies on fire with purple flames") the burning one wrapped in violet fire for as long as it burns
		void ShadowCloak(RE::Actor* a_f)
		{
			static auto* fx = RE::TESDataHandler::GetSingleton()->LookupForm<RE::TESEffectShader>(gen::kShadowburnShader, gen::kPlugin);
			if (fx && a_f && a_f->Is3DLoaded()) a_f->ApplyEffectShader(fx, kShadowSeconds, nullptr, false, false, nullptr, false);
		}
		// (Noah: "their death effect animations should use the mod we already do from dying by fire - the enemy should slowly
		// burn to a char just before despawning") one of the Shadowflame's dead: it died a fire death (its burn's killing blow
		// tells Frozen Electrocuted Combustion so - the body chars), and the violet fire goes on burning it down until it's
		// nearly time for the body to go
		void CorpseBurn(RE::Actor* a_f)
		{
			static auto* fx = RE::TESDataHandler::GetSingleton()->LookupForm<RE::TESEffectShader>(gen::kShadowburnShader, gen::kPlugin);
			if (fx && a_f && a_f->Is3DLoaded()) a_f->ApplyEffectShader(fx, std::max(2.0f, Settings::CorpseSeconds() * 0.8f), nullptr, false, false, nullptr, false);
		}
		void Shadowburn(RE::Actor* a_f, int a_t)
		{
			if (!a_f || a_f->IsDead()) return;
			const float perSec = Director::RoundHealth() * gen::kRounds.hpScale * 0.06f * 2.0f * UpgradeMult(a_t) * (0.7f + 0.3f * Arcana::Power());
			for (auto& s : g_shadow) if (!s.acid && s.who.get().get() == a_f) {   // (caught again: renewed to its full 4 s, never doubled)
				if (s.left < kShadowSeconds - 0.25f) Gun::Burn(a_f, perSec, kShadowSeconds - s.left, -1);
				s.left = kShadowSeconds;
				Gun::MarkDebuff(a_f, Gun::kDebuffShadow, kShadowSeconds);
				ShadowCloak(a_f);
				return;
			}
			// the fire's own burn (a fire flask's or a meteor arrow's: 6% of one of the night's dead a second), doubled,
			// grown with the sword's tier and your Arcana
			// (Noah, Dec 6: "its giving enemies red fire effects not purple" - its kill was told it died a fire death, and the fire-death
			// mod set the body alight in Skyrim's orange) no fire death: the violet fire burns the body down (CorpseBurn)
			Gun::Burn(a_f, perSec, kShadowSeconds, -1);
			g_shadow.push_back({ a_f->GetHandle(), kShadowSeconds, 0.0f });
			Gun::MarkDebuff(a_f, Gun::kDebuffShadow, kShadowSeconds);
			ShadowCloak(a_f);
		}
		// (Noah, Dec 7: the Herbalist's Sickle's acid - his pick "Fast burn": a strong 2 s burn, each hit renews it, never stacked) the
		// Shadowflame's numbers (the fire's burn doubled, grown with the tier and your Arcana) in acid: green, eating at them
		// (Noah, Dec 8: the green film over the body "looks cheap or flat" - "Sizzle on the zombie") where the acid is on one of the
		// dead it hisses and smokes, eating in: our own sizzle hung on the body (tools/acidlook2.py), the Melt's thicker
		// (Noah, Dec 8: the abilities' acid from Skyrim's own effects - his pick "Skyrim's poison hit") the struck one wears the game's
		// own poison effect (ChaurusPoisonFXShader: a green tinge, wisps rising off the body) while the acid burns; nothing of ours
		// (Dec 21, seen in his game: the struck one's acid read as a big soft green blob - against "no glowing balls") no shader over the
		// body any more: fine acid motes burst where it was struck (fx/poison_acid_hit.nif) and a few worn on it while the acid lasts
		// (fx/poison_acid_body.nif, TickShadow), as the coats' poisons are
		void AcidCloak(RE::Actor* a_f, float a_secs, bool a_big = false)
		{
			(void)a_secs; (void)a_big;
			if (a_f && a_f->Is3DLoaded()) Gun::QueueFx("CurseOfAlduin\\fx\\poison_acid_hit.nif", Gun::FoeCentre(a_f), 0.7f, 0.0f, 0.6f, false);
		}
		constexpr float kAcidSeconds = 5.0f;   // (Noah, Dec 9, 21:56: "Make the acid burn debuff last 5s for all the moves on the sickle")
		float AcidPerSec(int a_t) { return Director::RoundHealth() * gen::kRounds.hpScale * 0.06f * 2.0f * UpgradeMult(a_t) * (0.7f + 0.3f * Arcana::Power()); }
		void Acidburn(RE::Actor* a_f, int a_t)
		{
			if (!a_f || a_f->IsDead()) return;
			const float perSec = AcidPerSec(a_t);
			for (auto& s : g_shadow) if (s.acid && s.who.get().get() == a_f) {   // (hit again: renewed to its full 2 s, never doubled)
				if (s.left < kAcidSeconds - 0.25f) Gun::Burn(a_f, perSec, kAcidSeconds - s.left, -1);
				s.left = kAcidSeconds;
				Gun::MarkDebuff(a_f, Gun::kDebuffAcid, kAcidSeconds);
				AcidCloak(a_f, kAcidSeconds);
				return;
			}
			Gun::Burn(a_f, perSec, kAcidSeconds, -1);
			Gun::MarkDebuff(a_f, Gun::kDebuffAcid, kAcidSeconds);
			g_shadow.push_back({ a_f->GetHandle(), kAcidSeconds, 0.0f, true });
			AcidCloak(a_f, kAcidSeconds);
		}
		void TickShadow(float a_delta)
		{
			std::vector<RE::NiPoint3> blasts;
			for (auto& s : g_shadow) {
				auto a = s.who.get();
				if (!a) { s.left = 0; continue; }
				if (a->IsDead() && s.acid) { s.left = 0; continue; }   // (the acid's dead: no violet fire on them)
				if (a->IsDead()) {   // (Noah, the Alchemist's Tier III: "chain reaction") died burning: it bursts and sets those round it alight
					if (g_shadowChain && s.left > 0) blasts.push_back(a->GetPosition());
					CorpseBurn(a.get());
					s.left = 0;
					continue;
				}
				s.left -= a_delta;
				if (s.acid && (s.tick -= a_delta) <= 0) {   // (the acid worn while it lasts: a few fine motes every 0.4 s)
					s.tick = 0.4f;
					Gun::QueueFx("CurseOfAlduin\\fx\\poison_acid_body.nif", Gun::FoeCentre(a.get()), 1.0f, 0.0f, 0.5f, false);
				}
				// (Noah: "remove the purple ash pile" - Nocturnal's fire flaring at their feet brought its bed of embers, a pile of
				// ash with violet flames on it) the violet fire on the body alone
			}
			std::erase_if(g_shadow, [](const Shadowflame& s) { return s.left <= 0; });
			for (const auto& at : blasts) {
				Gun::ElemBurst(9, at + RE::NiPoint3{ 0, 0, 40.0f }, 1.2f, 0.0f, 0.6f);
				Gun::Ring("purple", at, 30.0f, 300.0f, 0.5f);
				Gun::QueueFx("CurseOfAlduin\\fx\\shadowfireball.nif", at + RE::NiPoint3{ 0, 0, 40.0f }, 2.6f, 0.0f, 0.5f, false);   // (Dec 6: violet, not Fireball's orange)
				Gun::AreaHurt(at, 300.0f, 0.3f * UpgradeMult(g_shadowTier), "");
				for (auto* f : NearFoes(at, 300.0f, 12)) Shadowburn(f, g_shadowTier);
			}
		}
		void FlaskBurst(const FlaskShot& f, const RE::NiPoint3& a_at)
		{
			if (f.el >= 0 && f.el < 6) Eggs::OnFlask(f.el, a_at);   // (the Alchemist's secret: its braziers, its wrapped dead, the Matriarch)
			if (f.el >= 0 && f.el < 6) {   // (Dec 9: the six made new - src/Flasks.inl)
				if (!f.child) NewFlaskBurst(f.el, f.tier, a_at);
				return;
			}
			if (f.el == 6) {  // (Noah: the Philosopher's Flask made the Mutagen Gauntlet - "Bouncing cluster", "6 bounces, fixed order") the cluster
				// bounces from one of the dead to the next, a flask of each element bursting on each in turn: fire, frost, shock, acid,
				// holy, void; once the three dragons fall each burst is its Legendary form ("Bigger bursts")
				const bool legend = AfterSovngarde();
				Gun::BlastSound("lightmassive", a_at, 0.8f);
				static constexpr const char* kModel[6] = { "fire", "frost", "shock", "poison", "sun", "blood" };
				std::vector<RE::ActorHandle> hit;
				RE::NiPoint3 from = a_at;
				float delay = 0.0f;
				for (int el = 0; el < 6; ++el) {
					RE::Actor* next = nullptr;
					float best = 1e9f;
					for (auto* fo : NearFoes(from, 1100.0f, 24)) {
						if (fo->IsDead() || std::any_of(hit.begin(), hit.end(), [fo](const RE::ActorHandle& h) { return h.get().get() == fo; })) continue;
						if (const float d = fo->GetPosition().GetDistance(from); d < best) best = d, next = fo;
					}
					RE::NiPoint3 to = next ? next->GetPosition() : from + RE::NiPoint3{ std::cos(el * 1.05f) * 260.0f, std::sin(el * 1.05f) * 260.0f, 0.0f };
					if (next) hit.push_back(next->GetHandle());
					const RE::NiPoint3 a0 = from + RE::NiPoint3{ 0, 0, 40.0f };
					constexpr float kFly = 0.35f;
					RE::NiPoint3 vel = (to - a0) * (1.0f / kFly);
					vel.z += 0.5f * 900.0f * kFly;
					const int tier = legend ? 3 : 1;
					Tasks::Later(delay, [el, tier, a0, vel]() {
						FlaskShot shot{ {}, el, tier, a0, false, false, 0.0f };
						Gun::Lob(std::string("CurseOfAlduin\\\\alchemist\\\\flask_") + kModel[el] + ".nif", a0, vel, 0.7f, [shot](const RE::NiPoint3& at) { FlaskBurst(shot, at); });
					});
					delay += kFly + 0.1f;
					from = to;
				}
				logger::info("alchemist: the Mutagen Gauntlet's cluster - {} of the dead to bounce through{}", hit.size(), legend ? " (Legendary)" : "");
				return;
			}
			// (Noah, the flasks redone: "Glass shatter + spell blast + lingering pool"; Tier I a bigger burst, Tier II a chain reaction,
			// Legendary an element cyclone) the glass breaks (Skyrim's oil lamp shattering), the element's own spell blast goes off,
			// and a pool of it lingers on the ground
			const int   t = f.tier;
			const float r = FlaskRadius(t) * (f.child ? 0.6f : 1.0f);
			const float share = FlaskShare(t) * (f.child ? 0.5f : 1.0f);
			Gun::QueueFx("CurseOfAlduin\\fx\\flask_glass.nif", a_at + RE::NiPoint3{ 0, 0, 10.0f }, f.child ? 0.35f : 0.5f, 0.0f, 1.0f, false);
			FlaskBlast(f.el, t, a_at, (f.child ? 0.6f : 1.0f) * 1.0f * (r / 230.0f), share, r);
			if (f.child) return;
			if (f.el == 5) {  // (Noah: the Bloodbloom made the Voidglass Flask - "Mana Void pull") Apocalypse's Mana Void: the dead round it
				// dragged in to where it broke for a second and a half (fxmap.ini flask_manavoid), then struck
				Gun::CycloneSpec cs;
				// (Noah, Dec 5: the void flask's effect "looks broken" - Apocalypse's blue blast, stretched) our own void, a dark violet churn
				cs.model = "CurseOfAlduin\\mv\\mv_puff_shadowfire.nif";
				cs.from = a_at, cs.fwd = { 0, 1, 0 }, cs.dist = 0.0f, cs.life = 1.5f, cs.size = std::max(0.6f, r / 420.0f), cs.fec = -1;
				cs.share = 0.03f * FlaskShare(t);
				cs.burst = [r, share](const RE::NiPoint3& at) { Gun::AreaHurt(at, r * 0.8f, 0.6f * share, ""); };
				Gun::ElemCyclone(std::move(cs));
			}
			if (t >= 2) {  // Tier II: a chain reaction - the dead it kills burst in its element themselves (once: no chain of chains)
				const auto caught = NearFoes(a_at, r, 16);
				std::vector<RE::ActorHandle> hs;
				for (auto* c : caught) hs.push_back(c->GetHandle());
				const int el = f.el;
				Tasks::Later(0.3f, [hs, el, t]() {
					int n = 0;
					for (auto& h : hs) {
						auto a = h.get();
						if (!a || !a->IsDead() || n >= 6) continue;
						FlaskShot child{ {}, el, t, a->GetPosition(), false, true, 0.0f };
						Tasks::Later(0.08f * static_cast<float>(n++), [child, at = a->GetPosition()]() { FlaskBurst(child, at); });
					}
				});
			}
			// (Noah: "remove the tornados to be only used on the class swords and the flasks should focus more on splash damage and crowd
			// control") each flask's Legendary its own burst - no cyclones
			if (t >= 3) {
				const float whole = Director::RoundHealth() * gen::kRounds.hpScale;
				const int   el = f.el;
				{   // (his Sounds tab) each flask's Legendary burst its own sound; the Voidglass's Lunar Tide as its pull lets go
					using S = gen::Sound;
					if (el == 0) Audio::Ui(S::sx_tier_firestorm, 0.85f);
					else if (el == 1) Audio::Ui(S::sx_tier_frostnova, 0.85f);
					else if (el == 2) Audio::Ui(S::sx_tier_lightningstrike, 0.85f);
					else if (el == 5) Audio::Ui(S::sx_tier_manavoid, 0.85f), Tasks::Later(1.6f, [] { Audio::Ui(gen::Sound::sx_tier_lunartide, 0.85f); });
				}
				switch (el) {
				case 0: {  // Fire: "Firestorm burst" - "Ring of fire outward": Skyrim's Fire Storm ring spreading out once (fxmap.ini flask_firestorm)
					// (Noah, Nov 27: "The fire flask blast size is massive ... like an expanding dome") its ring the preview's, baked, out to
					// exactly what it burns
					const float rr = r * 1.8f;
					Gun::BakedAt("flask_fire", a_at, rr / 125.0f, 0.1f);
					Gun::BlastSound("fireball", a_at, 0.9f);
					Tasks::Later(0.25f, [a_at, rr, share, whole]() {
						Gun::AreaHurt(a_at, rr, 1.2f * share, "");
						for (auto* fo : NearFoes(a_at, rr, 20)) Gun::Burn(fo, whole * 0.04f, 3.0f);
					});
					break;
				}
				case 1: {  // Frost: "Frost Nova instead" - "Slowed, not frozen": Apocalypse's Frost Nova, the dead at half speed for 5 s
					const float rr = r * 1.6f;
					Gun::BakedAt("flask_frost", a_at, rr / 125.0f, 0.1f);   // (the preview's ring, to what it slows)
					Gun::BlastSound("icevolley", a_at, 0.9f);
					Gun::AreaHurt(a_at, rr, 0.8f * share, "");
					for (auto* fo : NearFoes(a_at, rr, 20)) {
						if (fo->IsDead()) continue;
						fo->AsActorValueOwner()->ModActorValue(RE::ACTOR_VALUE_MODIFIER::kTemporary, RE::ActorValue::kSpeedMult, -50.0f);
						Tasks::Later(5.0f, [h = fo->GetHandle()]() { if (auto a = h.get()) a->AsActorValueOwner()->ModActorValue(RE::ACTOR_VALUE_MODIFIER::kTemporary, RE::ActorValue::kSpeedMult, 50.0f); });
					}
					break;
				}
				case 2: {  // Shock: "Lightning strikes" - three bolts from the sky round where it broke (Apocalypse's Lightning Strike look)
					auto foes = NearFoes(a_at, r * 1.8f, 3);
					for (int k = 0; k < 3; ++k) {
						RE::NiPoint3 at = k < static_cast<int>(foes.size()) ? foes[k]->GetPosition() : a_at + RE::NiPoint3{ std::cos(k * 2.1f) * r * 0.7f, std::sin(k * 2.1f) * r * 0.7f, 0.0f };
						Tasks::Later(0.25f * static_cast<float>(k), [at, share]() {
							Gun::QueueFx("CurseOfAlduin\\fx\\flask_strike.nif", at, 0.7f, 0.0f, 1.5f, false);
							Gun::BlastSound("runeshock", at, 0.8f);
							Gun::AreaHurt(at, 170.0f, 0.7f * share, "");
						});
					}
					break;
				}
				case 3: {  // Acid: "Splash split" - three smaller acid splashes round the first
					for (int k = 0; k < 3; ++k) {
						const RE::NiPoint3 at = a_at + RE::NiPoint3{ std::cos(k * 2.094f + 0.5f) * r * 0.8f, std::sin(k * 2.094f + 0.5f) * r * 0.8f, 0.0f };
						FlaskShot child{ {}, el, t, at, false, true, 0.0f };
						Tasks::Later(0.15f + 0.12f * static_cast<float>(k), [child, at]() { FlaskBurst(child, at); });
					}
					break;
				}
				case 4: {  // Holy Water: "a golden light beam ... from the sky" - the sunlit pillar and Mysticism's sunburst (Gun::SkyBeam)
					Gun::SkyBeam(a_at, 1.6f);
					Gun::BlastSound("lightmassive", a_at, 0.8f);
					const float rr = r * 1.2f;
					Tasks::Later(0.5f, [a_at, rr, share, whole]() {
						Gun::AreaHurt(a_at, rr, 1.5f * share, "");
						for (auto* fo : NearFoes(a_at, rr, 20)) { Gun::Burn(fo, whole * 0.03f, 3.0f); Gun::Knock(fo, 0.4f); }
					});
					break;
				}
				case 5: {  // Voidglass: "Pull + Lunar Tide" - once the pull ends, a Lunar Tide ring blasts them back out
					Tasks::Later(1.6f, [a_at, r, share]() {
						Gun::BakedAt("flask_blood", a_at, r * 1.5f / 125.0f);   // (the preview's ring, to what it throws back)
						Gun::BlastSound("lightmassive", a_at, 0.8f);
						Gun::AreaHurt(a_at, r * 1.5f, 1.0f * share, "");
						for (auto* fo : NearFoes(a_at, r * 1.5f, 20)) Gun::Knock(fo, 0.9f);
					});
					break;
				}
				default: break;
				}
			}
		}
		void TickGoldClouds(float a_delta)
		{
			for (auto& g : g_gold) {
				g.left -= a_delta;
				// the gilded that fell: they shatter in gold, and each drops extra Essence; the rest set free when the gold wears off
				for (auto it = g.gilded.begin(); it != g.gilded.end();) {
					auto* a = RE::TESForm::LookupByID<RE::Actor>(*it);
					if (!a) { g_gildedUntil.erase(*it); it = g.gilded.erase(it); continue; }
					if (a->IsDead()) {
						Gun::ElemBurst(8, a->GetPosition() + RE::NiPoint3{ 0, 0, 30.0f }, 0.7f, 0.0f, 0.8f);
						Points::Add(g.legend ? 150 : 100);
						g_gildedUntil.erase(*it);
						it = g.gilded.erase(it);
						continue;
					}
					if (g.left <= 0) { a->EnableAI(true); g_gildedUntil.erase(*it); }
					++it;
				}
			}
			std::erase_if(g_gold, [](const GoldCloud& g) { return g.left <= 0; });
		}
	}
	bool Gilded(RE::Actor* a_a)
	{
		if (!a_a) return false;
		auto it = g_gildedUntil.find(a_a->GetFormID());
		return it != g_gildedUntil.end() && std::chrono::steady_clock::now() < it->second;
	}
	void DevWyrm(std::string_view a_what, std::string_view a_plugin, RE::FormID a_id)
	{
		if (a_what == "base") g_wyrmPlugin = a_plugin, g_wyrmBase = a_id;
		else if (a_what == "play") { if (auto* f = Lookup(a_id, a_plugin)) Audio::Game(f->GetFormID(), RE::PlayerCharacter::GetSingleton(), 1.0f); }
		else if (a_what == "call") { g_wh.cool = 0; g_wh.aloft = false; CallWyrm(0); if (a_id) CallWyrm(1); g_wh.aloft = true; g_wh.called = true; }
		logger::info("dev: wyrm {} {} {:06X}", a_what, a_plugin, a_id);
	}
	bool ThrowFlask(RE::FormID) { return false; }  // (the flasks were spells: items now - TickAlchemy)
	namespace
	{
		float g_flaskCool = 0, g_philCool = 0;
		float g_flaskCools[6]{};   // (Noah, Dec 9: "Own cooldowns" - each flask's own recharge)
		std::chrono::steady_clock::time_point g_throwAt{};
		// (Noah, Dec 5: "the flasks don't feel good to play with at all they have the same animations as the daggers" - his pick, "Both":
		// tap for a quick toss, hold for an aimed arc) a held throw's arc: where it will come down, and the throw that gets it there
		struct FlaskAim { bool on = false, left = false; int el = -1; std::chrono::steady_clock::time_point t0{}; };
		FlaskAim g_aim;
		constexpr float kAimHold = 0.28f;      // (held longer than this, the throw is aimed)
		constexpr float kAimGrav = 900.0f;     // (an aimed flask falls as a stone does: a real arc)
		constexpr float kAimRange = 2400.0f;
		bool AimedThrow(bool a_left, RE::NiPoint3& a_from, RE::NiPoint3& a_vel, RE::NiPoint3& a_to)
		{
			auto* p = RE::PlayerCharacter::GetSingleton();
			auto* cam = RE::PlayerCamera::GetSingleton();
			if (!p || !cam || !cam->cameraRoot) return false;
			const auto& w = cam->cameraRoot->world;
			RE::NiPoint3 dir{ w.rotate.entry[0][1], w.rotate.entry[1][1], w.rotate.entry[2][1] };
			dir.Unitize();
			a_from = p->GetPosition() + RE::NiPoint3{ 0.0f, 0.0f, 110.0f };
			if (auto* root = p->Get3D(cam->IsInFirstPerson())) {
				if (auto* hand = root->GetObjectByName(a_left ? "NPC L Hand [LHnd]" : "NPC R Hand [RHnd]"); hand && hand->world.translate.GetDistance(p->GetPosition()) < 250.0f) a_from = hand->world.translate + dir * 10.0f;
			}
			a_to = Gun::CrosshairPoint(kAimRange);
			RE::NiPoint3 d = a_to - a_from;
			const float flat = std::hypot(d.x, d.y);
			// (the higher the farther, never a flat line: about half a second to a second and a quarter in the air)
			const float T = std::clamp(0.45f + flat / 2600.0f, 0.45f, 1.25f);
			a_vel = RE::NiPoint3{ d.x / T, d.y / T, (d.z + 0.5f * kAimGrav * T * T) / T };
			return true;
		}
		void LaunchFlaskAimed(int el, int t, const RE::NiPoint3& a_from, const RE::NiPoint3& a_vel);
		void ThrowFlaskEl(int el, bool a_left, bool a_aimed = false)
		{
			if (a_aimed) {
				RE::NiPoint3 from, vel, to;
				if (AimedThrow(a_left, from, vel, to)) {
					if (el >= 0 && el < 6) g_lastFlaskEl = el;
					LaunchFlaskAimed(el, el == 6 ? 0 : std::max(0, Kit::FlaskTier(el)), from, vel);
					return;
				}
			}
			if (el >= 0 && el < 6) g_lastFlaskEl = el;
			auto* p = RE::PlayerCharacter::GetSingleton();
			auto* cam = RE::PlayerCamera::GetSingleton();
			if (!p || !cam || !cam->cameraRoot) return;
			const int t = el == 6 ? 0 : std::max(0, Kit::FlaskTier(el));
			const auto& w = cam->cameraRoot->world;
			RE::NiPoint3 dir{ w.rotate.entry[0][1], w.rotate.entry[1][1], w.rotate.entry[2][1] };
			dir.Unitize();
			RE::NiPoint3 right{ dir.y, -dir.x, 0.0f };
			if (const float l = right.Length(); l > 1e-3f) right = right * (1.0f / l);
			RE::NiPoint3 from = w.translate + dir * 45.0f + right * (a_left ? -18.0f : 18.0f) + RE::NiPoint3{ 0.0f, 0.0f, -14.0f };
			RE::NiPoint3 aim = dir;
			// (Noah: "when throwing the potions in 3rd person the flasks itself aren't being thrown from the players arm it looks like
			// its coming from the camera angle") out of the hand that threw it, in either view - and in third person flown from the
			// hand at the crosshair's point ahead, not along the camera's line
			if (auto* root = p->Get3D(cam->IsInFirstPerson())) {
				if (auto* hand = root->GetObjectByName(a_left ? "NPC L Hand [LHnd]" : "NPC R Hand [RHnd]")) {
					const RE::NiPoint3 hp = hand->world.translate;
					if (hp.GetDistance(p->GetPosition()) < 250.0f) {
						from = hp + dir * 10.0f;
						if (!cam->IsInFirstPerson()) {
							aim = (w.translate + dir * 1800.0f) - from;
							if (aim.Length() > 1e-3f) aim.Unitize(); else aim = dir;
						}
					}
				}
			}
			// (Noah: "faster and straighter") about twice as fast, barely lifted: it flies near where the crosshair points
			const float speed = el == 6 ? 2500.0f : 2700.0f;
			g_lastThrowDir = aim;   // (the Dragonfire Flask's flame rolls on the way it was thrown)
			LaunchFlask(el, t, from, aim * speed + RE::NiPoint3{ 0.0f, 0.0f, 90.0f }, false);
		}
		int FlaskHeld(bool a_left)
		{
			auto* p = RE::PlayerCharacter::GetSingleton();
			auto* o = p ? p->GetEquippedObject(a_left) : nullptr;
			if (!o) return -1;
			for (int el = 0; el < 7; ++el) if (o == FlaskItem(el)) return el;
			return -1;
		}
	}
	// ---- the class swords (Noah: "base should be the sword with no special effects or abilities yet. tier 1 sends out arc
	// slashes from the blade ... that pierce enemies, swing in the color of the sword, on light attack swings. Tier 2 should give
	// the heavy attack an AOE attack, and tier 3 should have a unique ability per class that matches the classes build")
	RE::TESObjectWEAP* CarianBlade()
	{
		auto* f = RE::TESDataHandler::GetSingleton()->LookupForm(gen::kCarianWeap, gen::kPlugin);
		return f ? f->As<RE::TESObjectWEAP>() : nullptr;
	}
	// which class's sword: 0 the Summoner's Radiant Quarterstaff, 1 Destruction's Carian Wand, 2 the Alchemist's Shadowflame Whip,
	// 3 the Spellsword's Spellbound Rapier (-1: none of them)
	RE::TESObjectWEAP* ClassWeapon(int a_cls)
	{
		return a_cls == 0 ? Riftblade() : a_cls == 1 ? CarianBlade() : a_cls == 2 ? AlchemistKnife() : a_cls == 3 ? SpellswordBlade() : nullptr;
	}
	int SwordClass(const RE::TESForm* a_w)
	{
		if (!a_w) return -1;
		if (a_w == Riftblade()) return 0;
		if (a_w == CarianBlade()) return 1;
		if (a_w == AlchemistKnife()) return 2;
		if (a_w == SpellswordBlade()) return 3;
		return -1;
	}
	namespace
	{
		int LookKey(int a_cls)   // its row in gen::kBladeViz (tools/esp_ids.py BLADE_VIZ)
		{
			switch (a_cls) {
			case 0: return 2;
			case 1: return 1;
			case 2: return 0;
			case 3: return 3;   // (the Doomcaller's sword carries its own look: tools/doomlook.py)
			}
			return -1;
		}
		const char* ArcModel(int a_key)
		{
			static constexpr const char* kArc[10] = { "purple", "carian", "void", "red", "fire", "frost", "shock", "sun", "blood", "gold" };
			static std::string s[10];
			if (a_key < 0 || a_key > 9) a_key = 3;
			if (s[a_key].empty()) s[a_key] = std::string("CurseOfAlduin\\fx\\arc_") + kArc[a_key] + ".nif";
			return s[a_key].c_str();
		}
		// (Visual Animated Enchants) (Noah: "I still dont see any weapon animations on the sword itself ... the sword effects should
		// use the mods we installed for them. blue will have the lightning sword effect, red will have fire, white will have white
		// colored sunlight, and purple should be purple flames") each look takes the whole of a Visual Animated Enchants effect's
		// show - its enchantment shader on the blade and its animated art - from the effect of the mod's that looks that way (its
		// own, or the vanilla enchantment it remade): the plugin needs no master of theirs; without the mod the looks keep their glow
		// (Noah: "go through the mod that gives weapons effect animations and properly assign each one for every weapon in our
		// mod") every melee weapon of ours wears a look-only enchantment in its colour, its shader and art Visual Animated
		// Enchants' own (the plugin needs no master of theirs; without the mod the weapons are plain)
		void VaeWeapons()
		{
			// (Noah, 2026-11-24: "so we don't have to use that nexus mod") every weapon's look is our own now: its art fitted to its
			// model, hung on it in the hand (src/WeaponFx.cpp, tools/weaponfx.py) - no enchantment of Visual Animated Enchants' laid
			// on any weapon (one an older build gave is taken back)
			static bool done = false;
			if (done) return;
			done = true;
			auto* dh = RE::TESDataHandler::GetSingleton();
			for (const auto& [id, en] : gen::kVaeWeapons) {
				auto* w = dh->LookupForm<RE::TESObjectWEAP>(id, gen::kPlugin);
				auto* e = dh->LookupForm<RE::EnchantmentItem>(en, gen::kPlugin);
				if (w && e && w->formEnchanting == e) w->formEnchanting = nullptr, w->amountofEnchantment = 0;
			}
			logger::info("weapons: their looks are our own (no Visual Animated Enchants)");
		}
		void PatchLookArt()
		{
			VaeWeapons();
			static bool done = false;
			if (done) return;
			done = true;
			// (Noah, 2026-11-24: his picks on the Curse Weapon Effects page) each class weapon's look is its own fitted art now
			// (src/WeaponFx.cpp): the look enchantments keep no shader or art of their own - nothing laid over ours
			auto* dh = RE::TESDataHandler::GetSingleton();
			for (const auto& row : gen::kBladeVizFx) for (const auto id : row) {
				if (auto* m = dh->LookupForm<RE::EffectSetting>(id, gen::kPlugin)) m->data.enchantShader = nullptr, m->data.enchantEffectArt = nullptr;
			}
			logger::info("swords: the tier looks are our own fitted arts (no enchantment shader or art)");
		}
	}
	int AuraColour(int a_cls)   // (the armour's looks) 0 sun, 1 violet, 2 shadowfire, 3 fire, 4 frost, 5 shock, 6 light blue, 7 dark blue, 8 forest green
	{
		// (Noah, Nov 29: Destruction's look "a light blue"; the Spellsword's armour and look "dark blue", whatever its element)
		switch (a_cls) {
		case coffer::kSummoner: return 1;   // (Noah, Dec 5: "from gold to dark purple to match the class color and armor")
		case coffer::kDestruction: return 6;
		case coffer::kAlchemist: return 8;   // (Noah, Dec 5: "I also want the alchemist class color to be green since the summoner class color is already purple" - "Deep forest")
		default: return 7;
		}
	}
	int HandLookKey()
	{
		// (Noah, 2026-11-24) which of his picked looks the class weapon in your right hand wears (src/WeaponFx.cpp): its row in
		// gen::kBladeViz - the Dragon Slayer always, a class weapon from Tier I (the Spellbound Rapier bare-handed too)
		auto* p = RE::PlayerCharacter::GetSingleton();
		auto* w = p ? p->GetEquippedObject(false) : nullptr;
		if (!w) return -1;
		if (w == Slayer()) return 9;
		const int cls = SwordClass(w);
		const int t = Kit::TierOfWeapon(w);
		if (cls < 0 || t < 1 || cls == 2 || cls == 0) return -1;   // (Dec 5: the scythe wears its violet fire, not a look) (Dec 13: the Necromancer's scythe its own tier looks - src/Gun.cpp NecroLook; a look's culling hid its whole model from Tier I)
		const int key = LookKey(cls);
		// (Noah's final tier picks, Nov 27: tools/weaponfx.py BV_KEYS 10-17) Destruction's wand wears Sorcery at Tier I; at Legendary
		// the Summoner's quarterstaff and the Spellsword's rapier wear their look with a second laid over it
		// (Nov 29: one look through every tier - Tier I shows its faces alone, WeaponFx TierShows - so Sorcery at Tier I is retired)
		if (t >= 4 && key == 2) return 11;
		if (t >= 4 && key == 0) return 18;   // (Noah, Nov 29 afternoon: the Alchemist's Legendary "the most expressive" - its same flame twice over)
		if (t >= 4 && key >= 3 && key <= 8) return key + 9;
		return key;
	}
	int JavelinLook(const RE::TESForm* a_w, bool a_left)
	{
		// (Noah, Nov 27: "the javelins look effect to change depending on which element is being held in the other hand like the
		// spellsword") its look in fire, frost or shock by the spell in its other hand (anything else: fire)
		if (!a_w || a_w != Javelin()) return -1;
		const int el = JavElement(a_left);
		return el == 1 ? 1 : el == 2 ? 2 : 0;
	}
	RE::EnchantmentItem* BladeLook(const RE::TESObjectWEAP* a_w, int a_tier)
	{
		PatchLookArt();
		// (Noah: Destruction's "Carian Wands") the wands carry their cast, at every tier - the bolt is ours (WandCast)
		if (SwordClass(a_w) == 1) return RE::TESDataHandler::GetSingleton()->LookupForm<RE::EnchantmentItem>(gen::kCarianWandEnch, gen::kPlugin);
		int key = SwordClass(a_w) >= 0 ? LookKey(SwordClass(a_w)) : -1;
		if (a_w && a_w == Slayer()) return nullptr;   // (Noah, 2026-11-21: "remove the glow to only the engravings on the blade")
		// (Noah: "the static red effect is still on the spellbound blade I want that removed") the Spellbound Rapier wears no
		// look at all - other mods dress any fire enchantment in their own red art, whatever ours carries
		// (Noah: "I want the blade to show the element of the spell in my other hand") its element looks back; bare-handed, none
		// (Noah, Dec 5: the scythe "just looks like an enchanted weapon instead of a purple flaming scythe blade") no enchantment's glow on it:
		// its blade burns in violet fire instead (src/Gun.cpp TickWeaponFlame, tools/bladefx.py scythe)
		if (SwordClass(a_w) == 2) return nullptr;
		if (SwordClass(a_w) == 0) return nullptr;   // (Dec 13: the Necromancer's scythe - its tier looks, the picture's shadow, come next; the quarterstaff's void-light off)
		if (key < 0 || key == 3 || a_tier < 1) return nullptr;
		return RE::TESDataHandler::GetSingleton()->LookupForm<RE::EnchantmentItem>(gen::kBladeViz[key][std::clamp(a_tier, 1, 3) - 1], gen::kPlugin);
	}
	// a swing of a class sword (any swing, hit or miss - WonderProps hears it)
	namespace
	{
		// the swing's heading along the ground
		RE::NiPoint3 Flat(const RE::NiPoint3& a_dir, RE::PlayerCharacter* a_p)
		{
			RE::NiPoint3 f{ a_dir.x, a_dir.y, 0 };
			if (f.Length() < 1e-3f) f = { std::sin(a_p->GetAngleZ()), std::cos(a_p->GetAngleZ()), 0 };
			f.Unitize();
			return f;
		}
		// a point set down on the ground under it (or left at your feet's height where there's no land under it, indoors)
		RE::NiPoint3 OnGround(RE::NiPoint3 a_at, float a_feet)
		{
			a_at.z = a_feet;
			if (float land = 0; RE::TES::GetSingleton()->GetLandHeight(a_at, land) && std::abs(land - a_feet) < 150.0f) a_at.z = land;
			return a_at;
		}
		float SegDist(const RE::NiPoint3& a_c, const RE::NiPoint3& a_a, const RE::NiPoint3& a_b)
		{
			const RE::NiPoint3 ab = a_b - a_a;
			const float L = ab.SqrLength();
			const float k = L > 1e-4f ? std::clamp((a_c - a_a).Dot(ab) / L, 0.0f, 1.0f) : 0.0f;
			return a_c.GetDistance(a_a + ab * k);
		}
	}
	// (Noah: "tier 2 should be a smaller cyclone tornado like the shadowflame one ... tier 3 ... the cyclone tornado"; "each class's
	// own element"; the Destruction's "all the elements in one tornado, fire, ice, lightning"; the Spellsword's "the element in the
	// opposite hand") every class sword's heavy attack: a cyclone rising where the blow lands and rolling on along the ground,
	// dragging the dead in and catching all it touches in the class's element, bursting at its end - small at Tier II, large
	// at Tier III. Its look is the effects map's (fxmap.ini cyclone_<element>: Skyrim's Cyclone shout and the College's fire
	// pillar, coloured)
	// (Noah: "the weapon's description, it's way too long ... the base weapon should have its own description. The tier 1 should
	// have the description for what the tier 1 does ... You can also still see the charge bar on the weapons") the inventory's
	// item card for our swords: what the sword is, and what its tier does - and no charge bar (their tier looks are an
	// enchantment of looks alone, with charge that never runs down). The card's own text is laid over with ours each time the
	// game fills it, and redrawn
	namespace
	{
		struct Card { const char* name; const char* base; const char* tier[3]; };
		// (Noah, 2026-11-12: "update all the weapons descriptions so they are short and to the point")
		inline const Card kCards[] = {
			// (Noah, Nov 27 test of 3edd0b7: "All the weapons descriptions needs to be updated with the changes too") each class's own
			// moves, as they unlock: Light at Tier I, Heavy at Tier II, Special at Tier III (his pick)
			// (Dec 13: the Necromancer's scythe, his picture's model - its moves are the next build; until then the card says so)
			{ "Necromancer's Scythe", "The Necromancer's scythe of bone and shadow, swung in two hands. Its moves wake as it is upgraded.",
				{ "Tier I - Death Mark: your light blows mark the dead for 10 s; the marked take 25% more.", "Tier II - Soul Rip: your heavy tears the soul from every marked one within 8 m, even those that died in the last 3 s - a quarter of a zombie's health - and each heals you 3%.",
				  "Legendary - Soul-fed Blade: ten souls ripped ignite the scythe in shadow for 8 s; every hit marks and rips at once." } },
			{ "Carian Wand", "The Battle-mage's wand, held in either hand. Hold attack to cast: a magic pebble, a fast crystal of starlight that strikes hard (twice a second).",
				{ "Tier I - Ricochet Pebble: the pebble bounces from the one it strikes on to two more within 6 m.", "Tier II - Storm of Pebbles: four pebbles a second while held, each bouncing once.",
				  "Legendary - Arcane Ray: hold for a thin, steady ray of blue light that burns through every one of the dead along it." } },
			{ "Herbalist's Sickle", "The Alchemist's sickle, its green-glass edge dripping acid. Swung in either hand; the other stays free for a spell.",
				{ "Tier I - Hooking Slash: each light blow that lands coats the dead in acid - a strong burn for 5 s, renewed by every hit.",
				  "Tier II - Acid Ball: a light swing throws a glob of acid where you look; it bursts on what it strikes, a quarter of a zombie's health and the acid's burn to all within 5 m (every 2 s).",
				  "Legendary - Acid Shockwave: a heavy blow sends a ring of acid out 5 m round you - half a zombie's health and the burn to each (every 5 s). With a poison on the blade, both become that poison's own attacks." } },
			{ "Word-Wall Blade", "The Doomcaller's greatsword: black stone in a dark iron frame, the old words cut down its blade. Every kill with it takes 2 s off the shout you are waiting on.",
				{ "Tier I - Grasping Dead: a light cut that lands calls a dead hand up out of the ground; it closes round the struck one and holds it 1.5 s. Bosses are slowed instead.",
				  "Tier II - Black Tide: a heavy sends a low wave of black smoke 8 m ahead; everything in its way is knocked down and loses half a zombie's health (every 5 s).",
				  "Legendary - Doom: every 15 kills the sword wakes. Your next shout costs no cooldown and strikes twice as hard." } },
			// (Noah, 2026-11-21: the descriptions approved) Skyrim's own staff, its card in our words
			{ "Spectral Javelin", "The Battle-mage's wonder, carried on your back. Hold attack to charge, let go to throw: a spectral blast that slows the dead for 5 s, bigger the longer you held. It leaps on to others nearby (up to 3 at full charge), then flies back to your hand, cutting all in its way.", {} },
			// (Noah, Dec 14, B7/B8: every item's card current, with what each debuff does and how long)
			{ "Catalyst Wand", "The Alchemist's wonder. Hold attack to pour a beam of all six blade poisons braided together into up to 3 of the dead: each bleeds (5 s), is weakened (5 s), set burning (4 s), drained (2 s), paralysed (1.5 s) and frenzied (6 s). Costs a little magicka a second.", {} },
			{ "Bonelord's Greatblade", "The Necromancer's wonder, a greatsword of fused bone. Heavy blows fling Shadow Cleave, a wave of shadow through a 10 m line (half a zombie's health to each). Every 20 kills a Bonelord rises to fight beside you for 20 s (one at a time).", {} },
		};
	}
	// (Dec 23: the inventory's card holds four lines - a longer text ran off it, and the Carian Wand III's hung the game, Skyrim shrinking letters for ever to fit it) the
	// class weapons' cards there, said short: what it does at the tier it is at
	namespace
	{
		struct ShortCard { const char* name; const char* at[4]; };
		inline const ShortCard kShort[] = {
			{ "Necromancer's Scythe", { "Bone and shadow, swung in two hands. Its moves wake as it is upgraded at the Echo Altar.",
				"Light blows lay Death Mark for 10 s: the marked take 25% more damage.",
				"Light: Death Mark (10 s, 25% more damage). Heavy: Soul Rip tears a quarter of a zombie's health from every marked one within 8 m and heals you 3% each.",
				"Light: Death Mark. Heavy: Soul Rip on every marked one within 8 m, healing 3% each. Ten souls ignite it for 8 s: every hit marks and rips at once." } },
			{ "Carian Wand", { "Hold attack to cast a fast crystal of starlight, twice a second. Works in either hand.",
				"Hold attack to cast crystals of starlight, twice a second. Each bounces on to 2 more of the dead within 6 m.",
				"Hold attack for a storm of crystals, four a second. Each bounces on once.",
				"Hold attack for the Arcane Ray: a steady beam that burns through every one of the dead along it." } },
			{ "Herbalist's Sickle", { "The Alchemist's sickle. Swung in either hand; cast a poison with the other to coat it.",
				"Light blows coat the dead in acid: a strong burn for 5 s, renewed by each hit.",
				"Light: acid burn for 5 s, and every 2 s an Acid Ball that bursts 5 m wide for a quarter of a zombie's health. A poison changes it.",
				"Light: Acid Ball, a quarter of a zombie's health in 5 m, every 2 s. Heavy: Acid Shockwave, half, 5 m, every 5 s. A poison on the blade changes both." } },
			{ "Word-Wall Blade", { "Black stone in dark iron. Each kill with it takes 2 s off the shout you are waiting on.",
				"Each kill takes 2 s off your shout. Light: Grasping Dead - a hand comes up and holds the struck one 1.5 s.",
				"Kills take 2 s off your shout. Light: a dead hand holds the struck 1.5 s. Heavy: Black Tide knocks down all 8 m ahead, half a zombie's health, every 5 s.",
				"Light: a hand holds the struck 1.5 s. Heavy: Black Tide, 8 m, every 5 s. Every 15 kills Doom wakes: your next shout is free and strikes twice as hard." } },
			{ "Spectral Javelin", { "Hold attack to charge, let go to throw: a blast that slows the dead for 5 s. It leaps on to up to 3 more, then flies home, cutting all in its way.", "Hold attack to charge, let go to throw: a blast that slows the dead for 5 s. It leaps on to up to 3 more, then flies home, cutting all in its way.", "Hold attack to charge, let go to throw: a blast that slows the dead for 5 s. It leaps on to up to 3 more, then flies home, cutting all in its way.", "Hold attack to charge, let go to throw: a blast that slows the dead for 5 s. It leaps on to up to 3 more, then flies home, cutting all in its way." } },
			{ "Catalyst Wand", { "Hold attack: a beam of all six blade poisons into up to 3 of the dead - bled, burned, weakened, drained, paralysed and frenzied. Costs a little magicka a second.", "Hold attack: a beam of all six blade poisons into up to 3 of the dead - bled, burned, weakened, drained, paralysed and frenzied. Costs a little magicka a second.", "Hold attack: a beam of all six blade poisons into up to 3 of the dead - bled, burned, weakened, drained, paralysed and frenzied. Costs a little magicka a second.", "Hold attack: a beam of all six blade poisons into up to 3 of the dead - bled, burned, weakened, drained, paralysed and frenzied. Costs a little magicka a second." } },
			{ "Bonelord's Greatblade", { "Heavy blows fling a wave of shadow through a 10 m line. Every 20 kills a Bonelord rises to fight beside you for 20 s.", "Heavy blows fling a wave of shadow through a 10 m line. Every 20 kills a Bonelord rises to fight beside you for 20 s.", "Heavy blows fling a wave of shadow through a 10 m line. Every 20 kills a Bonelord rises to fight beside you for 20 s.", "Heavy blows fling a wave of shadow through a 10 m line. Every 20 kills a Bonelord rises to fight beside you for 20 s." } },
		};
	}
	// (Noah, Nov 26 doc: "only the Lore Cards to show players what the weapon theyre holding does") the card of the weapon in
	// your hand, at its tier: its name and what it does
	bool HeldCard(std::string& a_title, std::string& a_text)
	{
		auto* p = RE::PlayerCharacter::GetSingleton();
		auto* o = p ? p->GetEquippedObject(false) : nullptr;
		if (!o || !o->GetName() || !o->GetName()[0]) return false;
		const std::string nm = o->GetName();
		for (const auto& k : kCards) {
			if (nm.rfind(k.name, 0) != 0) continue;
			const std::string rest = nm.substr(std::strlen(k.name));
			const int t = rest.rfind(" III", 0) == 0 || rest.find("Ascend") != std::string::npos ? 3 : rest.rfind(" II", 0) == 0 ? 2 : rest.rfind(" I", 0) == 0 ? 1 : 0;
			a_title = nm;
			a_text = k.base;   // (every move unlocked so far: a tier keeps the ones before it)
			for (int i = 0; i < t && i < 3; ++i) if (k.tier[i]) a_text += std::string("\n") + k.tier[i];
			return true;
		}
		return false;
	}
	// (Dec 17, his game: the Carian Wand's card showed a charge bar - "it's unlimited, so it shouldn't be on the inventory card") the card's
	// charge meters hidden on our items' cards (whichever of the card's known names this menu uses; the one found is logged once)
	void HideCardCharge(RE::GFxMovieView* a_mv)
	{
		if (!a_mv) return;
		static const char* kBase[] = { "_root.Menu_mc.ItemCard_mc", "_root.Menu_mc.itemCard", "_root.Menu_mc.ItemCardFadeHolder_mc.ItemCard_mc",
			"_root.Menu_mc.itemCardFadeHolder.ItemCard_mc", "_root.ItemCard_mc", "_root.Menu_mc.ItemCardFadeHolder.ItemCard_mc" };
		static const char* kMeter[] = { "ChargeMeter_Default", "ChargeMeter_Enchantment", "ChargeMeter_SoulGem", "ChargeMeter_Weapon", "ChargeMeter", "EnchantmentMeter", "WeaponChargeMeter" };
		static int said = 0;
		for (const char* b : kBase) for (const char* m : kMeter) {
			const std::string path = std::string(b) + "." + m;
			RE::GFxValue v;
			if (!a_mv->GetVariable(&v, path.c_str()) || !v.IsDisplayObject()) continue;
			a_mv->SetVariable((path + "._visible").c_str(), RE::GFxValue(false));
			if (said++ < 4) logger::info("cards: charge meter hidden ({})", path);
		}
	}
	// a card whose words came out "undefined" or empty: filled with what our plugin says of the item by that name
	void FixBlankCard(RE::ItemCard* a_card, RE::GFxMovieView* a_movie, const char* a_update, const std::string& a_name)
	{
		if (!a_card || !a_card->view) return;
		bool blank = false;
		for (const char* f : { "description", "effects" }) {
			RE::GFxValue v;
			if (a_card->obj.GetMember(f, &v) && v.IsString() && v.GetString() && std::string_view(v.GetString()).find("undefined") != std::string_view::npos) blank = true;
		}
		if (!blank) return;
		static std::unordered_map<std::string, std::string> texts;
		if (texts.empty()) {
			auto* dh = RE::TESDataHandler::GetSingleton();
			auto keep = [&](RE::TESForm* f, const std::string& t) { if (f && f->GetName() && f->GetName()[0] && !t.empty()) texts.try_emplace(f->GetName(), t); };
			auto ours = [](RE::TESForm* f) { return f && f->GetFile(0) && f->GetFile(0)->GetFilename() == gen::kPlugin; };
			for (auto* w : dh->GetFormArray<RE::TESObjectWEAP>()) if (ours(w)) { RE::BSString d; w->GetDescription(d, w); keep(w, d.c_str()); }
			for (auto* a : dh->GetFormArray<RE::TESObjectARMO>()) if (ours(a)) { RE::BSString d; a->GetDescription(d, a); keep(a, d.c_str()); }
			for (auto* sp : dh->GetFormArray<RE::SpellItem>()) if (ours(sp)) {
				RE::BSString d; sp->GetDescription(d, sp);
				std::string t = d.c_str();
				if (t.empty()) for (auto* e : sp->effects) if (e && e->baseEffect && e->baseEffect->magicItemDescription.c_str() && e->baseEffect->magicItemDescription.c_str()[0]) { t = e->baseEffect->magicItemDescription.c_str(); break; }
				keep(sp, t);
			}
			texts.try_emplace("", "");
		}
		std::string want;
		for (const auto& [n, t] : texts) if (!n.empty() && a_name.rfind(n, 0) == 0 && t.size() > want.size()) want = t;
		if (want.empty()) want = "A weapon of the Curse of Alduin.";
		RE::GFxValue text;
		a_card->view->CreateString(&text, want.c_str());
		for (const char* f : { "description", "effects" }) {
			RE::GFxValue v;
			if (!a_card->obj.GetMember(f, &v) || !v.IsString() || !v.GetString() || !v.GetString()[0] || std::string_view(v.GetString()).find("undefined") != std::string_view::npos) a_card->obj.SetMember(f, text);
		}
		if (a_movie) a_movie->Invoke(a_update, nullptr, &a_card->obj, 1);
		if (static int said = 0; said++ < 20) logger::info("cards: {} read undefined - filled: {}", a_name, want);
	}
	// (Dec 23: the Carian Wand III's card still showed "undefined" with its words in both of the card's fields - Dear Diary's card writes the word itself) every text on
	// the card itself that reads undefined given the item's words
	void SweepUndefined(RE::GFxValue a_obj, const std::string& a_want, int a_depth, int& a_left)
	{
		if (a_depth > 4 || --a_left < 0) return;
		std::vector<std::pair<std::string, RE::GFxValue>> kids;
		a_obj.VisitMembers([&](const char* n, const RE::GFxValue& v) { if (n && n[0] != '_' && v.IsDisplayObject()) kids.emplace_back(n, v); });
		for (auto& [n, k] : kids) {
			RE::GFxValue t;
			if (k.GetMember("text", &t) && t.IsString() && t.GetString()) {
				const std::string_view x(t.GetString());
				if (x.find("undefined") != std::string_view::npos) {
					k.SetText(a_want.c_str());
					if (static int said = 0; said++ < 8) logger::info("cards: the field {} read undefined - given its words", n);
				}
			} else SweepUndefined(k, a_want, a_depth + 1, a_left);
		}
	}
	// the Magic menu's card too: a spell of ours that reads "undefined" gets its own words
	void TickMagicCard()
	{
		auto* ui = RE::UI::GetSingleton();
		if (!ui || !ui->IsMenuOpen(RE::MagicMenu::MENU_NAME)) return;
		auto menu = ui->GetMenu<RE::MagicMenu>();
		if (!menu || !menu->uiMovie) return;
		auto* card = menu->GetRuntimeData().itemCard;
		if (!card || !card->obj.IsObject() || !card->view) return;
		RE::GFxValue name;
		if (!card->obj.GetMember("name", &name) || !name.IsString() || !name.GetString()) return;
		FixBlankCard(card, menu->uiMovie.get(), "_root.Menu_mc.UpdateItemCardInfo", name.GetString());
		// (Dec 23) a spell of ours you tap costs its magicka once: the card said "per sec" (it is carried by a held cast)
		static const std::unordered_set<std::string> kHeld{ "Chain Lightning", "Sunbeam" };
		RE::GFxValue ct;
		if (card->obj.GetMember("castTime", &ct) && ct.IsNumber() && ct.GetNumber() == 0.0 && !kHeld.contains(name.GetString())) {
			static const std::unordered_set<std::string> kTapped = [] {
				std::unordered_set<std::string> o;
				if (auto* dh = RE::TESDataHandler::GetSingleton()) for (auto* sp : dh->GetFormArray<RE::SpellItem>())
					if (sp && sp->GetFile(0) && sp->GetFile(0)->GetFilename() == gen::kPlugin && sp->GetName() && sp->GetName()[0]) o.insert(sp->GetName());
				return o;
			}();
			if (kTapped.contains(name.GetString())) {
				card->obj.SetMember("castTime", RE::GFxValue(0.5));
				menu->uiMovie->Invoke("_root.Menu_mc.UpdateItemCardInfo", nullptr, &card->obj, 1);
			}
		}
	}
	void TickItemCard()
	{
		auto* ui = RE::UI::GetSingleton();
		if (!ui || !ui->IsMenuOpen(RE::InventoryMenu::MENU_NAME)) return;
		auto menu = ui->GetMenu<RE::InventoryMenu>();
		if (!menu || !menu->uiMovie) return;
		auto* card = menu->GetRuntimeData().itemCard;
		if (!card || !card->obj.IsObject() || !card->view) return;
		RE::GFxValue name;
		if (!card->obj.GetMember("name", &name) || !name.IsString() || !name.GetString()) return;
		const std::string nm = name.GetString();
		static const Card kFlasks[] = {
			{ "Dragonfire Flask", "A wave of dragon's-breath flame rolls across the ground for 3.5 s; the dead it crosses burn (6% of one a second for 2 s).", {} },
			{ "Stormcaller Flask", "A storm cloud hangs over where it breaks for 3.5 s, its lightning striking the dead below and stunning them.", {} },
			{ "Draugr's Breath", "Ancient tomb frost freezes the dead solid for 2 s. The next blow shatters them.", {} },
			{ "Aetherium Shard", "Aetherium shards orbit where it lands for 3.5 s, cutting and slowing (40%) all who cross them.", {} },
			{ "Gravewell", "A dark rift drags the dead in for 3.5 s and crushes them.", {} },
			{ "Thu'um Flask", "It shatters with Unrelenting Force, hurling every one of the dead back.", {} },
		};
		static constexpr const char* kFlaskTier[3] = { "Tier I: 15% wider, a quarter harder, recharges 10% faster.", "Tier II: 30% wider, half again as hard, 20% faster.", "Legendary." };
		static constexpr const char* kFlaskLegend[6] = { "Legendary: the burning dead set others alight.", "Legendary: one huge final bolt stuns all beneath it.",
			"Legendary: a shattering's ice shatters the frozen beside it.", "Legendary: at the end the shards fly out, each through a line of the dead.",
			"Legendary: the rift implodes with a heavy blow.", "Legendary: a second, stronger shout a moment later." };
		static const Card kSets[] = {
			{ "Necromancer Set", "The Necromancer's blackened iron, torn violet shroud and horned skull. Its tier sets how many summons you can have out.", { "Tier I: 2 summons out at once.", "Tier II: 3 summons out at once.", "Tier III: 4 summons out at once." } },
			{ "Battle-mage Set", "The Battle-mage's midnight robe, engraved steel and star-carved plates.", { "Tier I: your spells cost 10% less magicka.", "Tier II: each spell kill gives back 4% of your magicka.", "Tier III: Overcharge hits 25% harder." } },
			{ "Alchemist Set", "The Alchemist's leaf bronze and torn green hood. Every debuff you lay on the dead lasts longer.", { "Tier I: debuffs last 4 s longer.", "Tier II: debuffs last 7 s longer.", "Tier III: debuffs last 10 s longer." } },
			{ "Doomcaller Set", "The Doomcaller's black leather, hood and torn cloak.", { "Tier I: your shouts recharge 10% faster.", "Tier II: each kill of your sword takes 3 s off a shout instead of 2.", "Tier III: your shouts recharge 25% faster." } },
		};
		std::string want;
		const Card* c = nullptr;
		// (Noah, Dec 15: "the tier 3 herbalists sickle doesn't have a inventory description in its card" - its name with a tier word
		// before or after it) found wherever its name stands in the card's title, its tier from " I/II/III" or the word Legendary
		std::size_t at = std::string::npos;
		for (const auto& k : kCards) if ((at = nm.find(k.name)) != std::string::npos) { c = &k; break; }
		if (c) {
			const std::string rest = nm.substr(at + std::strlen(c->name));
			const bool legend = nm.find("Legendary") != std::string::npos;
			const int t = legend || rest.rfind(" III", 0) == 0 || rest.find("Ascend") != std::string::npos ? 3 : rest.rfind(" II", 0) == 0 ? 2 : rest.rfind(" I", 0) == 0 ? 1 : 0;
			want = c->base;   // (Noah, Nov 27: every move unlocked so far - a tier keeps the ones before it)
			for (int i = 0; i < t && i < 3; ++i) if (c->tier[i]) want += std::string(" ") + c->tier[i];
			for (const auto& k : kShort) if (std::string_view(k.name) == c->name) want = k.at[std::clamp(t, 0, 3)];
		}
		if (want.size() > 170) { want.resize(170); if (const auto sp = want.rfind(' '); sp != std::string::npos) want.resize(sp); }   // (never enough to run off the card: four lines)
		for (int e = 0; !c && e < 6; ++e) if (nm == kFlasks[e].name) {
			c = &kFlasks[e];
			const int t = std::clamp(Kit::FlaskTier(e), 0, 3);
			want = std::string(c->base) + (t >= 3 ? std::string(" ") + kFlaskLegend[e] : t >= 1 ? std::string(" ") + kFlaskTier[t - 1] : std::string{});
			if (want.size() < 145) want += " Never runs out.";
		}
		for (int k = 0; !c && k < 4; ++k) if (nm.rfind(kSets[k].name, 0) == 0) {
			c = &kSets[k];
			const int t = std::clamp(Kit::ArmourTier(k), 0, 3);
			want = std::string(c->base) + " " + std::to_string(5 + 5 * t) + "% less harm taken." + (t >= 1 ? std::string(" ") + c->tier[t - 1] : std::string(k == 0 ? " Base: 1 summon out." : k == 2 ? " Base: 2 s longer." : ""));
		}
		if (!c) {
			// (Noah, Dec 15: "PLEASE MAKE SURE EVERY WEAPON SPELL AND TIERS ON ALL MY MODS WEAPONS HAVE DESCRIPTIONS") any other card that
			// reads "undefined" or nothing gets its item's own description from our plugin (its DESC, or its first effect's)
			FixBlankCard(card, menu->uiMovie.get(), "_root.Menu_mc.UpdateItemCardInfo", nm);
			return;
		}
		// the field the card shows its text from: whichever holds the long one (or the effects line)
		const char* field = nullptr;
		for (const char* f : { "description", "effects" }) {   // (the one with tiers in it, else the one with any text, else effects)
			RE::GFxValue v;
			if (card->obj.GetMember(f, &v) && v.IsString() && v.GetString() && std::string(v.GetString()).find("Tier") != std::string::npos) { field = f; break; }
		}
		for (const char* f : { "description", "effects" }) {
			RE::GFxValue v;
			if (!field && card->obj.GetMember(f, &v) && v.IsString() && v.GetString() && v.GetString()[0]) field = f;
		}
		if (!field) field = "effects";
		RE::GFxValue cur;
		bool same = card->obj.GetMember(field, &cur) && cur.IsString() && cur.GetString() && want == cur.GetString();
		// (Dec 17, his game: Herbalist's Sickle III "The description also says undefined" - its words were in one field and the card
		// showed the other, still "undefined": never left alone while either field reads blank or undefined)
		for (const char* f : { "description", "effects" }) {
			RE::GFxValue v;
			if (card->obj.GetMember(f, &v) && (!v.IsString() || !v.GetString() || !v.GetString()[0] || std::string_view(v.GetString()).find("undefined") != std::string_view::npos)) same = false;
		}
		// (Noah, Dec 5: "the description for the scythe says undefined" - the card's charge taken away left the enchanted weapon's card
		// reading a charge that wasn't there) its charge kept, full
		RE::GFxValue ch;
		const bool full = !card->obj.HasMember("charge") || (card->obj.GetMember("charge", &ch) && ch.IsNumber() && ch.GetNumber() >= 100.0);
		// (Dec 23, every card looked at in his game: Carian Wand III and Herbalist's Sickle III still showed "undefined" - their words were in the card's
		// fields, but Dear Diary had written its text a moment later, from before them) written again a few times over the second after an item is chosen
		static std::string lastNm;
		static auto lastAt = std::chrono::steady_clock::now();
		static int  beats = 0;
		const auto now = std::chrono::steady_clock::now();
		if (nm != lastNm) lastNm = nm, lastAt = now, beats = 0;
		if (same && beats < 6 && now - lastAt > std::chrono::milliseconds(120 + 180 * beats)) same = false, ++beats;
		for (const char* c : { "_root.Menu_mc.itemCard", "_root.Menu_mc.itemCardFadeHolder.ItemCard_mc", "_root.Menu_mc.ItemCardFadeHolder_mc.ItemCard_mc" }) {
			RE::GFxValue cv;
			int left = 80;
			if (beats <= 6 && menu->uiMovie->GetVariable(&cv, c) && cv.IsDisplayObject()) { SweepUndefined(cv, want, 0, left); break; }
		}
		if (same && full) { HideCardCharge(menu->uiMovie.get()); return; }
		RE::GFxValue text;
		card->view->CreateString(&text, want.c_str());
		card->obj.SetMember(field, text);
		// (Noah, Dec 6: Shadowflame Scythe II's card still said "undefined" - the card drew its text from the other field, empty) both
		// fields hold it, so whichever the card shows has the words
		for (const char* f : { "description", "effects" }) {
			RE::GFxValue v;
			if (std::strcmp(f, field) != 0 && (!card->obj.GetMember(f, &v) || !v.IsString() || !v.GetString() || !v.GetString()[0] || std::string_view(v.GetString()).find("undefined") != std::string_view::npos)) card->obj.SetMember(f, text);
		}
		if (card->obj.HasMember("charge")) card->obj.SetMember("charge", RE::GFxValue(100.0));
		menu->uiMovie->Invoke("_root.Menu_mc.UpdateItemCardInfo", nullptr, &card->obj, 1);
		HideCardCharge(menu->uiMovie.get());
		if (static int said = 0; said++ < 12) logger::info("cards: {} - its card laid over ({}, charge full): {}", nm, field, want);
	}
	// (Noah, Dec 8: "none of the class weapons have ultimates anymore" - only the Specials unlocked at Legendary; the ladder's
	// kill meter and its four ultimates are gone)
	namespace
	{
		float                g_ascK = 1.0f;   // the swing under way's Ascend size (ClassCyclone reads it)
		int AscOf(const RE::TESForm* a_w) { return std::max(0, Kit::TierOfWeapon(a_w) - 3); }
		float AscDmg(int a_asc) { return 1.0f + 0.15f * a_asc; }
		float AscSize(int a_asc) { return 1.0f + 0.10f * a_asc; }
	}
	void ClassCyclone(int a_cls, int a_key, int a_t, float a_pw, RE::SpellItem* a_spell, const RE::NiPoint3& a_me, const RE::NiPoint3& a_dir)
	{
		auto* p = RE::PlayerCharacter::GetSingleton();
		if (!p) return;
		// its element: Summoner white light, Destruction the storm of all three, Shadowflame violet fire, the Spellsword the spell
		// in its other hand (its blade's look key: 4 fire 5 frost 6 shock 7 sun 8 blood; a bare blade, fire)
		enum El { kSun, kStorm, kShadow, kFire, kFrost, kShock, kBlood };
		int el = a_cls == 0 ? kSun : a_cls == 1 ? kStorm : a_cls == 2 ? kShadow : kFire;
		if (a_cls == 3) el = a_key == 5 ? kFrost : a_key == 6 ? kShock : a_key == 7 ? kSun : a_key == 8 ? kBlood : kFire;
		static constexpr const char* kModel[7] = { "white", "storm", "violet", "fire", "frost", "shock", "blood" };
		static constexpr const char* kRing[7] = { "white", "blue", "purple", "fire", "frost", "shock", "blood" };
		static constexpr int kBurst[7] = { 4, 2, 9, 0, 1, 2, 5 };   // (Gun::ElemBurst: 0 fire 1 frost 2 shock 4 sun 5 blood 9 shadowfire)
		static constexpr int kFec[7] = { -1, 2, -1, 0, 1, 2, -1 };   // (the Shadowflame's: no orange fire death - its violet one, touch below)     // (how its dead die: burning, frozen, shocked)
		static constexpr const char* kSound[7] = { "lightmassive", "shockmass", "fireball", "fireball", "icevolley", "runeshock", "bloodplague" };
		const bool big = a_t >= 3;
		const RE::NiPoint3 fwd = Flat(a_dir, p);
		const RE::NiPoint3 from = OnGround(a_me + fwd * 380.0f, a_me.z);   // (seen in game: risen 120 units ahead, its funnel swallowed the camera - the whole screen white and orange)
		if (a_cls == 0) return;   // (Noah, Dec 13: "Models in game now, moves after" - the Necromancer's scythe is in; its Death Mark / Soul Rip / Soul-fed blade come next, so the quarterstaff's old moves are off)
		if (a_cls == 0) {
			// (Noah, the Radiant Quarterstaff reworked: "Sun pillar strike") Auriel's sunbeam slams down where the blow lands, searing all
			// round it - Tier II smaller, Tier III great (fxmap.ini sun_strike: Dawnguard's own)
			// (Noah, clip 10: "the heavy attack should cast the light beam from the sky closer to the player where the enemy was
			// hit") on the one your blow reaches - the nearest of the dead just ahead - else a step in front of you
			RE::NiPoint3 at = OnGround(a_me + fwd * 170.0f, a_me.z);
			{
				float best = 1e9f;
				for (auto* f : NearFoes(a_me + fwd * 150.0f, 260.0f, 12)) {
					const float d = f->GetPosition().GetDistance(a_me);
					if (d < best) best = d, at = OnGround(f->GetPosition(), a_me.z);
				}
			}
			const float sz = big ? 1.0f : 0.65f, r = big ? 420.0f : 280.0f;
			// (Noah: "Cast the real Sunbeam") Mysticism's own Sunbeam down out of the sky (Gun::SkyBeam; without Mysticism the sunlit pillar)
			Gun::SkyBeam(at, big ? 2.0f : 1.4f, true);   // (Noah, 2026-11-25: white)
			(void)sz;
			Gun::BlastSound("lightmassive", at, 0.9f);
			const float pw = a_pw, whole = Director::RoundHealth() * gen::kRounds.hpScale;
			Tasks::Later(0.5f, [at, r, pw, whole, big]() {   // (the sun's bolt lands about half a second on)
				Gun::Ring("void", at, 30.0f, r, 0.6f);   // (Noah, Dec 5: the Summoner in its robe's dark purple)
				Gun::AreaHurt(at, r, (big ? 0.55f : 0.4f) * pw, "");
				for (auto* f : NearFoes(at, r, 20)) { Gun::Burn(f, whole * 0.04f * pw, 3.0f); Gun::Knock(f, 0.6f); }
			});
			logger::info("swords: the Void Staff's pillar ({})", big ? "great" : "small");
			return;
		}
		// (seen in game: a burst and ring set off 120 units before your eyes filled the whole screen orange as the cyclone rose)
		// the cyclone rises on its own, heard, not flashed
		Gun::BlastSound(kSound[el], from, 0.8f);
		const int t = a_t;
		const float pw = a_pw;
		auto* spell = a_spell;
		Gun::CycloneSpec cs;
		cs.model = std::string("CurseOfAlduin\\fx\\cyclone_") + kModel[el] + ".nif";
		cs.from = from, cs.fwd = fwd;
		// (Noah: "make the tornadoes / cyclones last. For 10 seconds", then "Make the tornadoes last 5 seconds") five seconds rolling on: each beat of it a little lighter, the
		// whole of it about twice what the old two-second one did
		cs.dist = big ? 1100.0f : 750.0f, cs.life = 5.0f, cs.size = big ? 1.0f : 0.6f;
		cs.share = (big ? 0.09f : 0.06f) * pw * 0.8f;
		cs.fec = kFec[el];
		const float whole = Director::RoundHealth() * gen::kRounds.hpScale;
		cs.touch = [el, t, pw, whole, spell](RE::Actor* a) {
			if (!a || a->IsDead()) return;
			Gun::Knock(a, 0.3f);
			switch (el) {
			case kShadow: Shadowburn(a, t); if (a->IsDead()) CorpseBurn(a); break;
			case kStorm: {   // (fire, ice and lightning in one: each it catches struck by one of the three in turn)
				static int k = 0;
				const int e = (k++) % 3;
				Gun::ElemBurst(e, a->GetPosition() + RE::NiPoint3{ 0, 0, 70.0f }, 0.4f, 0.0f, 0.4f);
				if (e == 0) Gun::Burn(a, whole * 0.04f * pw, 3.0f);
				break;
			}
			case kSun: Gun::Burn(a, whole * 0.04f * pw, 3.0f); break;
			default:
				// (the Spellsword's: the spell in the other hand, cast on each it catches)
				if (spell) CastFrom(RE::PlayerCharacter::GetSingleton(), spell, a);
				else if (el == kFire) Gun::Burn(a, whole * 0.04f * pw, 3.0f);
				break;
			}
		};
		const int burstEl = kBurst[el], fec = kFec[el];
		const char* ring = kRing[el];
		const char* snd = kSound[el];
		cs.burst = [el, burstEl, fec, ring, snd, big, t, pw](const RE::NiPoint3& at) {
			const float sz = big ? 1.0f : 0.65f;
			Gun::ElemBurst(burstEl, at + RE::NiPoint3{ 0, 0, 80.0f }, 2.0f * sz, 0.0f, 0.8f);
			if (el == kStorm) {   // (its three elements bursting together)
				Gun::ElemBurst(0, at + RE::NiPoint3{ 60, 0, 60.0f }, 1.2f * sz, 0.05f, 0.6f);
				Gun::ElemBurst(1, at + RE::NiPoint3{ -40, 50, 60.0f }, 1.2f * sz, 0.1f, 0.6f);
			}
			Gun::Ring(ring, at, 40.0f, 420.0f * sz, 0.7f);
			Gun::BlastSound(snd, at, 1.0f);
			const int was = Gun::FecElem(fec);
			Gun::AreaHurt(at, 330.0f * sz, 0.4f * pw, "");
			Gun::FecElem(was);
			for (auto* f : NearFoes(at, 330.0f * sz, 20)) {
				if (el == kShadow) Shadowburn(f, t);
				Gun::Knock(f, 0.6f);
			}
		};
		cs.size *= g_ascK;   // (each Ascend 10% bigger)
		Gun::ElemCyclone(std::move(cs));
		logger::info("swords: a {} cyclone of {} (tier {})", big ? "large" : "small", kModel[el], a_t);
	}
	void MaceSwing(bool a_power)
	{
		auto* p = RE::PlayerCharacter::GetSingleton();
		auto* w = p ? p->GetEquippedObject(false) : nullptr;
		if (p && SwordClass(w) < 0 && SwordClass(p->GetEquippedObject(true)) == 2) w = p->GetEquippedObject(true);   // (the sickle in the left hand)
		if (p && w && w == Soulcaller() && p->AsActorState()->IsWeaponDrawn()) {   // (Dec 13: the Necromancer's wonder, the Bonelord's Greatblade)
			static auto lastG = std::chrono::steady_clock::now() - std::chrono::seconds(5);
			const auto nowG = std::chrono::steady_clock::now();
			if (nowG - lastG < std::chrono::milliseconds(200)) return;
			lastG = nowG;
			GreatbladeSwing(a_power);
			return;
		}
		const int cls = SwordClass(w);
		if (!p || cls < 0 || !p->AsActorState()->IsWeaponDrawn()) return;
		static auto last = std::chrono::steady_clock::now() - std::chrono::seconds(5);  // (one swing heard from both bodies)
		const auto now = std::chrono::steady_clock::now();
		if (now - last < std::chrono::milliseconds(200)) return;
		last = now;
		// (Noah, Nov 27 final: each class's own moves - src/ClassMoves.inl) the old arcs and cyclones give way to them
		if (cls != 1) { MovesSwing(cls, a_power, w); return; }
		// (Dec 20, the full test: the Battle-mage's class weapon is the Carian Wand, whose powers are its casts (Dec 12, his picks) - a
		// heavy swung with it still raised the old Destruction sword's storm cyclone at Tier II+, and lights its arc bolts: none of his)
		if (cls == 1) return;
		const int t = std::clamp(Kit::TierOfWeapon(w), 0, 3);
		if (t < 1) return;
		const int asc = AscOf(w);
		g_ascK = AscSize(asc);
		const float pw = UpgradeMult(t) * (0.7f + 0.3f * Arcana::Power()) * AscDmg(asc);
		const RE::NiPoint3 dir = Gun::SwingDir();
		const RE::NiPoint3 me = p->GetPosition();
		const int key = LookKey(cls);
		RE::SpellItem* spell = nullptr;
		if (cls == 3) if (const int i = Arcana::Hands()[0] >= 0 ? Arcana::Hands()[0] : BladeSpell(); i >= 0) spell = Arcana::Spell(i);
		if (!a_power) {
			// Tier I on: the arc slash, in the sword's colour, through every one of the dead in its path
			Gun::SlashSpec sl;
			// (Noah: "Compact magic projectiles" - each class's bolt in its element; the Destruction sword's fire, frost and lightning
			// in turn, swing after swing)
			static int turn = 0;
			const int bolt = cls == 1 ? 4 + (turn++ % 3) : key;
			sl.model = ArcModel(bolt);
			sl.from = Gun::SwingFrom();
			sl.dir = dir;
			sl.roll = Gun::SwingRoll(dir);
			sl.range = 1400.0f + 200.0f * t;
			// (seen in game: the bolts left the blade at a third of their size at 2,300 a second - never seen) a bolt at its full
			// size from the blade, at a spell's own pace - the Radiant Quarterstaff's spectral wave still a crescent that grows
			const bool isBolt = true;   // (Noah, clip 10: the Radiant Quarterstaff's a white sun ball now, a bolt like the rest)
			sl.bolt = isBolt;
			if (isBolt) sl.speed = 1150.0f;
			sl.scale = ((isBolt ? 1.3f : 0.9f) + 0.15f * t) * AscSize(asc);
			sl.share = BladeShare(w->As<RE::TESObjectWEAP>()) * (0.7f + 0.3f * Arcana::Power()) * AscDmg(asc);   // (the blade's own light blow, at its tier)
			sl.flingKill = 16.0f;   // (Noah: "send enemies flying if the slash kills them")
			// (Noah: "when enemies are killed by my sword swinging on them, they explode in golden fire instead of purple fire") Skyrim's
			// fire death burns orange whatever it's asked: the Shadowflame's dead die in its own violet fire instead (below)
			sl.onHit = [cls, t, bolt](RE::Actor* a, bool killed) {
				if (killed && a && cls == 2) { CorpseBurn(a); Gun::ElemBurst(9, a->GetPosition() + RE::NiPoint3{ 0, 0, 60.0f }, 0.6f, 0.0f, 0.6f); }
				if (killed || !a) return;
				if (cls == 2) Shadowburn(a, t);                                   // shadowflame
				else if (cls == 1) Gun::ElemBurst(bolt - 4, a->GetPosition() + RE::NiPoint3{ 0, 0, 70.0f }, 0.35f, 0.0f, 0.4f);   // (its element bursting on each it passes through)
			};
			Gun::Slash(sl);
			return;
		}
		if (t >= 2) ClassCyclone(cls, key, t, pw, spell, me, dir);
	}
	// (Noah: "the dragon slayer sword's light attacks should send golden fire slashes that burn 2x damage to dragon enemies, and
	// heavy attack should rain golden fire meteors on any enemies within 30 meters for 5s after each heavy attack swing")
	namespace
	{
		float g_goldRain = 0, g_goldNext = 0;
		bool IsDragon(RE::Actor* a_a)
		{
			static auto* kw = RE::TESForm::LookupByID<RE::BGSKeyword>(0x035D59);   // ActorTypeDragon
			auto* race = a_a ? a_a->GetRace() : nullptr;
			return kw && race && race->HasKeyword(kw);
		}
		float SlayerTop() { return UpgradeMult(AfterSovngarde() ? kWonderUps + 1 : kWonderUps); }
		// the gold fire's burn on one struck: twice over on a dragon
		// (Noah, Dec 20: "the dragon slayer sword should give a Golden Fire debuff that does 2x fire damage for 5s and the dragon slayer
		// sword should deal double damage to dragons" - his picks: the look "Skyrim's fire in gold", on dragons "All of it") the Golden
		// Fire: twice the fire debuff's burn a second, 5 s, renewed by each hit, the body wreathed in gold flame; on a dragon the burn
		// doubled again and the blow itself landed twice
		constexpr float kGoldSecs = 5.0f;
		void GoldBurn(RE::Actor* a_a, float a_share)
		{
			if (!a_a || a_a->IsDead()) return;
			const float whole = Director::RoundHealth() * gen::kRounds.hpScale;
			const bool dragon = IsDragon(a_a);
			Gun::Burn(a_a, whole * 0.06f * 2.0f * SlayerTop() * (dragon ? 2.0f : 1.0f), kGoldSecs, 10);
			if (dragon && a_share > 0) Gun::HurtOne(a_a, a_share);   // (the blow itself doubled on a dragon)
			static auto* fx = RE::TESDataHandler::GetSingleton()->LookupForm<RE::TESEffectShader>(gen::kGoldburnShader, gen::kPlugin);
			if (fx && a_a->Is3DLoaded()) a_a->ApplyEffectShader(fx, kGoldSecs, nullptr, false, false, nullptr, false);
			Gun::ElemBurst(8, a_a->GetPosition() + RE::NiPoint3{ 0, 0, 60.0f }, 0.45f, 0.0f, 0.4f);
		}
		void TickGoldRain(RE::PlayerCharacter* p, float a_delta)
		{
			if (g_goldRain <= 0 || !p) return;
			g_goldRain -= a_delta;
			if ((g_goldNext -= a_delta) > 0) return;
			g_goldNext = 0.6f;
			const auto foes = NearFoes(p->GetPosition(), 1400.0f, 40);   // (20 m)
			if (foes.empty()) return;
			static std::size_t turn = 0;
			auto* f = foes[(turn++) % foes.size()];   // (a different one each time, round the ones near you)
			const float share = BladeShare(Slayer()) * (0.7f + 0.3f * Arcana::Power());
			// (the look Noah kept: Skyrim's fireball in gold, small, homing; a small burst where it lands)
			Gun::MeteorAt(f, true, 0.8f, [share](const RE::NiPoint3& hit) {
				Gun::FxBlastSized("fireball", hit, 0.45f);
				Gun::ElemBurst(8, hit + RE::NiPoint3{ 0, 0, 30.0f }, 0.8f, 0.0f, 0.5f);
				for (auto* g : NearFoes(hit, 190.0f, 12)) GoldBurn(g, share * 1.6f);
			});
		}
	}
	// (Dec 20) a blow of the Dragon Slayer's own blade: the Golden Fire on the struck, and on a dragon the blow landed twice
	void SlayerHit(RE::Actor* a_t, bool a_power)
	{
		if (!a_t || a_t->IsDead()) return;
		GoldBurn(a_t, BladeShare(Slayer()) * (a_power ? 1.7f : 1.0f) * (0.7f + 0.3f * Arcana::Power()));
	}
	void SlayerKill() {}       // (its dragon embers are gone: the heavy attack's rain of gold has their place)
	int  SlayerEmbers() { return 0; }
	void SlayerSwing(bool a_power)
	{
		auto* p = RE::PlayerCharacter::GetSingleton();
		if (!p) return;
		static auto last = std::chrono::steady_clock::now() - std::chrono::seconds(5);
		const auto now = std::chrono::steady_clock::now();
		if (now - last < std::chrono::milliseconds(200)) return;   // (one swing heard from both bodies)
		last = now;
		if (!a_power) { const RE::NiPoint3 at = p->GetPosition() + RE::NiPoint3{ 0, 0, 100.0f }; Gun::Sfx(gen::Sound::sx_slayer_swing, &at, 0.7f); }   // (Dec 15)
		if (a_power) {
			Audio::LoopStart(7106, gen::Sound::sx_slayer_heavy_loop, p), Audio::LoopVolume(7106, 0.6f);   // (his Sounds tab: the five seconds of golden fire)
			Tasks::Later(5.0f, [] { Audio::LoopStop(7106, 700); });
			// (Noah: "the heavy attack ... should spawn meteors from the sky that look like the smaller fireballs for 5 seconds on enemies
			// within 20 meters of the player" - "About 8 per swing") five seconds of small golden fireballs out of the sky, one every 0.6 s,
			// each chasing one of the dead near you (TickGoldRain); a swing during it starts the five seconds over
			g_goldRain = 5.0f, g_goldNext = 0.0f;
			Gun::BlastSound("fireball", p->GetPosition(), 0.7f);
			// (Noah, 2026-11-12: "Correction for dragon slayer sword can you remove the tornado") the rain alone
			logger::info("swords: the Dragon Slayer calls down five seconds of golden fireballs");
			return;
		}
		// (Noah: "Light attack for the Dragon Slayer sword should shoot a fireball that is golden flames and deals 2x damage to dragon
		// type enemies") a light swing: a fireball of golden flame (Skyrim's own fireball, in gold), bursting on the first it strikes
		const RE::NiPoint3 dir = Gun::SwingDir();
		Gun::SlashSpec sl;
		sl.model = ArcModel(9);
		sl.from = Gun::SwingFrom();
		sl.dir = dir;
		sl.roll = 0.0f;
		sl.speed = 1150.0f, sl.range = 2200.0f, sl.radius = 90.0f, sl.scale = 1.4f, sl.stopOnHit = true, sl.bolt = true;   // (seen in game: at a third of its size and 2,700 a second it was never seen)
		const float share = BladeShare(Slayer()) * (0.7f + 0.3f * Arcana::Power());   // (its own light blow)
		sl.share = share;
		sl.flingKill = 16.0f;
		sl.onHit = [share](RE::Actor* a, bool killed) { if (a && !killed) GoldBurn(a, share); };
		Gun::Slash(sl);
	}
	// each frame's sword upkeep: the Summoner's circling blades of light (Tier III, drawn), the Alchemist's chain reaction
	void TickSwords(float a_delta)
	{
		auto* p = RE::PlayerCharacter::GetSingleton();
		auto* w = p ? p->GetEquippedObject(false) : nullptr;
		const int cls = SwordClass(w);
		const int t = cls >= 0 ? std::clamp(Kit::TierOfWeapon(w), 0, 3) : 0;
		const bool drawn = p && p->AsActorState()->IsWeaponDrawn();
		TickGoldRain(p, a_delta);
		// (Noah: "85% is good"; "make them required") the class swords are Light Greatswords' own models, drawn at 85% in the hand
		// and at the side - a long sword in one hand - in both bodies, every frame (the game sets a model's size again as it
		// moves between hand and sheath)
		// (Noah, clips 315-321: "the alchemist sword was stuck on my character's back"; the class swords unseen in the hand) Light
		// Greatswords' models are greatswords: each names the back as its sheath (its Prn), so the game hangs our one-handed
		// sword there - and a one-handed draw only ever takes a sword from the hip, so it stayed on the back, in both bodies, and
		// the first-person body has no back to see. Ours is moved by hand: in the hand from the moment it's drawn to the moment
		// it's put away, on the back the rest of the time
		if (p) {
			for (const bool fp : { false, true }) {
				auto& bip = p->GetBiped(fp);
				if (!bip) continue;
				auto& o = bip->objects[RE::BIPED_OBJECT::kOneHandSword];
				if (!o.item || SwordClass(o.item) < 0 || !o.partClone) continue;
				// (only Light Greatswords' long blades: the Animated Armoury weapons the classes carry now are their own size)
				auto* ow = o.item->As<RE::TESObjectWEAP>();
				if (!ow || !std::string_view(ow->GetModel()).contains("hipblades")) continue;
				if (std::abs(o.partClone->local.scale - 0.85f) > 0.001f) o.partClone->local.scale = 0.85f;
				// (Noah, clips 8-9: the blade unseen in the hand after a night began, and gone as it was put away in first person)
				// it was moved between the hand and the back by hand - fighting the game's own draw and sheathe; its model now
				// names the hip as its sheath (ArmorForge::BuildHipBlades), so the game moves it itself
			}
		}
		// (Noah: "Both layered") the look's Vibrant Weapons art along the blade in your hand - an ability of ours, laid on while
		// a class sword at Tier I or more (or the Dragon Slayer) is in your right hand, taken off as soon as it isn't
		if (static float art = 0; p && (art -= a_delta) <= 0) {
			art = 0.25f;
			int key = cls >= 0 && t >= 1 ? LookKey(cls) : -1;
			if (w && w == Slayer()) key = -1;   // (Noah, 2026-11-21: the Dragon Slayer glows only in its engravings - no art round it)
			if (key == 3) key = -1;   // (the Spellbound Rapier bare-handed: no look)
			if (key == 1) key = -1;   // (Noah: the wands - no element look in the hand, only the tip's orb)
			// (Noah: "the ice effect ... was floating" - the Radiant Quarterstaff put away on the back, its art still hung where the
			// hand was) the art along the blade only while it's drawn
			if (!p->AsActorState()->IsWeaponDrawn()) key = -1;
			// (Noah: "when I change it to ice, my sword is still on fire") its enchantment's look was only set when the kit was synced:
			// the moment the other hand's element changes, the blade is given its new look (taken off and on again)
			// (Noah, Nov 27: "the class weapons like to switch automatically when I put them away and I'm holding more than 1 class
			// weapon") putting it away made the key change (-1) and took the blade off and on again - which let the game pick the
			// other class weapon for that hand. Only a change of element (while drawn) re-dresses it now
			static int lastSs = -2;
			if (cls == 3 && p->AsActorState()->IsWeaponDrawn() && key != lastSs) {
				if (lastSs != -2) Kit::SyncWeapons(true);
				lastSs = key;
			}
			auto* dh = RE::TESDataHandler::GetSingleton();
			// (Noah, 2026-11-24) the old Vibrant Weapons art round the blade is gone: each look is its own fitted art (src/WeaponFx.cpp)
			RE::SpellItem* want = nullptr;
			for (const auto id : gen::kBladeVizArt) {   // (every other look's taken off - a saved game may still wear one)
				if (auto* sp = dh->LookupForm<RE::SpellItem>(id, gen::kPlugin); sp && sp != want && p->HasSpell(sp)) p->RemoveSpell(sp);
			}
			if (want && !p->HasSpell(want)) {
				p->AddSpell(want);
				logger::info("swords: blade art {}", key);
			}
			// (Noah: "The green animation circling the sword, I want that to be changed to a golden color instead of green, but keep the
			// same animation") the Dragon Slayer's art round the blade coloured gold, in both bodies
			if (want && key == 9) for (const bool fp : { false, true }) if (auto* root = p->Get3D(fp)) Gun::TintGold(root->GetObjectByName("WEAPON"));
			// (Noah, clips 8-9: the Radiant Quarterstaff's art showed frost-blue and green - "should be white") the Summoner's in white
			if (want && key == 2) for (const bool fp : { false, true }) if (auto* root = p->Get3D(fp)) Gun::TintPal(root->GetObjectByName("WEAPON"), "textures\\CurseOfAlduin\\fx\\pal_void.dds", false);
			// (Noah, 2026-11-21: "The swords gold glow effect is only visible in first person it goes away in third person. the weapon
			// effects are in a teal color") in the third-person body the look's art doesn't hang under the WEAPON node - it stayed its
			// own teal: the art's own model, wherever it hangs, coloured too
			if ((key == 9 || key == 2) && want) {
				std::vector<const RE::BGSArtObject*> arts;
				const auto addArts = [&](RE::MagicItem* a_mi) {
					if (!a_mi) return;
					for (auto* ef : a_mi->effects) if (ef && ef->baseEffect) for (auto* ar : { ef->baseEffect->data.castingArt, ef->baseEffect->data.hitEffectArt, ef->baseEffect->data.enchantEffectArt }) if (ar) arts.push_back(ar);
				};
				addArts(want);
				if (w) if (auto* wp = w->As<RE::TESObjectWEAP>()) addArts(wp->formEnchanting);
				if (auto* pl = RE::ProcessLists::GetSingleton(); pl && !arts.empty()) pl->ForEachModelEffect([&](RE::ModelReferenceEffect* e) {
					if (e && !e->finished && e->target.get().get() == p && std::find(arts.begin(), arts.end(), e->artObject) != arts.end()) {
						if (auto* o = e->artObject3D.get()) {
							if (key == 9) Gun::TintGold(o);
							else Gun::TintPal(o, "textures\\CurseOfAlduin\\fx\\pal_void.dds", false);
						}
					}
					return RE::BSContainer::ForEachResult::kContinue;
				});
			}
			// (Noah, clips 301-302: the Shadowflame Whip and the Spellbound Rapier unseen in the hand, in both views) a flask's
			// throw hides the hand's weapon node from the release to the end of the throw: never left hidden once no throw is on
			if (!Gun::Throwing()) {
				for (const bool fp : { false, true }) {
					auto* root = p->Get3D(fp);
					for (const char* nm : { "WEAPON", "SHIELD" }) {
						if (auto* n = root ? root->GetObjectByName(nm) : nullptr; n && n->GetAppCulled()) {
							n->SetAppCulled(false);
							logger::warn("swords: {} {} node was left hidden - shown again", fp ? "1st" : "3rd", nm);
						}
					}
				}
			}
			// and what the hand holds, written down each time the blade changes (its model, where it is, what of it is hidden)
			static const RE::TESForm* seen = nullptr;
			static float since = -1.0f;
			if (w != seen) seen = w, since = 0.0f;
			else if (since >= 0.0f && (since += 0.25f) >= 1.0f) {   // (a moment after: its model is in the hand by then)
				since = -1.0f;
				for (const bool fp : { false, true }) {
					auto& bip = p->GetBiped(fp);
					auto* clone = bip ? bip->objects[RE::BIPED_OBJECT::kOneHandSword].partClone.get() : nullptr;
					if (!clone) { logger::info("swords: {} hand holds no model", fp ? "1st" : "3rd"); continue; }
					int shapes = 0, hidden = 0;
					std::string up;
					for (auto* q = clone->parent; q; q = q->parent) if (q->GetAppCulled()) up += std::string(q->name.c_str()) + " ";
					RE::BSVisit::TraverseScenegraphGeometries(clone, [&](RE::BSGeometry* g) { ++shapes; if (g->GetAppCulled()) ++hidden; return RE::BSVisit::BSVisitControl::kContinue; });
					logger::info("swords: {} hand model '{}' culled {} scale {:.2f} world {:.2f} at ({:.0f},{:.0f},{:.0f}) parent '{}' shapes {} hidden {} hidden above: {}", fp ? "1st" : "3rd",
						clone->name.c_str(), clone->GetAppCulled(), clone->local.scale, clone->world.scale, clone->world.translate.x, clone->world.translate.y, clone->world.translate.z,
						clone->parent ? clone->parent->name.c_str() : "none", shapes, hidden, up.empty() ? "none" : up);
				}
			}
		}
		g_shadowChain = false;   // (Noah: the Tier III cyclone replaces the burning dead's explosions)
		g_shadowTier = std::max(1, t);
		// (Noah, Nov 29: the Summoner's Special is Radiant Orbit again - three orbs of light circling you; the Battle-mage's Familiar)
		MovesTick(a_delta);
		// the Dragon Slayer, a wonder above every tier: its gold dragonfire look always
		if (static float sl = 0; (sl -= a_delta) <= 0) {
			sl = 2.0f;
			if (auto* d = Slayer(); d && p) {
				// (Noah, 2026-11-11: "The dragon slayer sword should be the dragon bone katana with a golden fire weapon animation")
				// Visual Animated Enchants' golden fire along the blade again (its Dawnbreaker sunfire, at the look's height), with
				// its art circling the blade (TickSwords); a little charge so Skyrim draws it, and its looks cost none
				// (Noah, 2026-11-21: "remove the glow to only the engravings on the blade") no enchantment's look on it at all - its runes
				// glow on their own; its golden fireballs are its swings' own (SlayerSwing)
				if (d->formEnchanting) {
					d->formEnchanting = nullptr;
					d->amountofEnchantment = 0;
					auto* em = RE::ActorEquipManager::GetSingleton();
					if (em && p->GetEquippedObject(false) == d && !ItemMenusOpen()) {
						em->UnequipObject(p, d, nullptr, 1, nullptr, false, false, false, true);
						em->EquipObject(p, d, nullptr, 1, nullptr, false, false, false, true);
					}
				}
			}
		}
	}
	void TickShadowflame(float a_delta) { TickShadow(a_delta); }

	float WeaponBlock(RE::Actor*) { return -1.0f; }   // (the Spellsword's Spell Aegis: how much of a blocked blow gets through, -1 none of its)
	bool FlaskSwingBlocked(bool a_left)
	{
		const int el = FlaskHeld(a_left);
		if (el < 0 || el == 6) return false;   // (the Flask Lock Pistol: Skyrim's staff cast plays)
		// (Noah: "my character is still making swing grunt sounds when throwing") Skyrim's own swing never plays with a flask in
		// hand - its grunt came with it, whatever voice you had; the throw is all ours (the arm posed by hand, Gun's PoseThrow)
		return true;
	}
	int FlaskElementInHand(bool a_left) { return FlaskHeld(a_left); }
	bool FlaskInHand(bool a_left)
	{
		auto* p = RE::PlayerCharacter::GetSingleton();
		// (Dec 10, 22:18: the wonder the Catalyst Wand - held like a staff, its attack held pours its stream: GauntletBeam.inl)
		return p && p->AsActorState()->IsWeaponDrawn() && FlaskHeld(a_left) >= 0;
	}
	namespace
	{
#include "GauntletBeam.inl"
	}
	void FlaskAttackUp(bool a_left)
	{
		if (FlaskHeld(a_left) == 6) g_gb.held = false;
		// (Noah, Dec 9: "remove the trajectory when aiming it so it's the one throwing way" - his pick "Quick throw only") the throw
		// goes on the press (FlaskAttack); letting go does nothing
		g_aim = {};
		return;
		// (Noah, Dec 5 - "Both") let go: a tap tossed it at once, quick and flat; held, it flies the aimed arc to where the aim showed
		if (!g_aim.on || g_aim.left != a_left) return;
		const float held = std::chrono::duration<float>(std::chrono::steady_clock::now() - g_aim.t0).count();
		const int   el = g_aim.el;
		g_aim = {};
		if (FlaskHeld(a_left) != el || Gun::Throwing()) return;
		float& cool = g_flaskCool;
		if (cool > 0) return;
		cool = 0.9f * (Kit::ArmourTier(coffer::kAlchemist) >= 1 ? 0.85f : 1.0f);
		g_throwAt = std::chrono::steady_clock::now();
		const bool aimed = held >= kAimHold;
		Gun::StartThrow(a_left, [el, a_left, aimed]() { ThrowFlaskEl(el, a_left, aimed); });
	}
	bool FlaskAimPath(std::vector<RE::NiPoint3>& a_out)
	{
		a_out.clear();
		return false;   // (Dec 9: no arc drawn - quick throw only)
		if (!g_aim.on || std::chrono::duration<float>(std::chrono::steady_clock::now() - g_aim.t0).count() < kAimHold) return false;
		if (FlaskHeld(g_aim.left) != g_aim.el) { g_aim = {}; return false; }
		RE::NiPoint3 from, vel, to;
		if (!AimedThrow(g_aim.left, from, vel, to)) return false;
		const float flat = std::hypot(to.x - from.x, to.y - from.y);
		const float T = std::clamp(0.45f + flat / 2600.0f, 0.45f, 1.25f);
		for (int i = 1; i <= 24; ++i) {
			const float t = T * static_cast<float>(i) / 24.0f;
			a_out.push_back(from + vel * t + RE::NiPoint3{ 0.0f, 0.0f, -0.5f * kAimGrav * t * t });
		}
		return true;
	}
	int FlaskAimElement() { return g_aim.on ? g_aim.el : -1; }
	float FlaskAimRadius() { return g_aim.on && g_aim.el >= 0 && g_aim.el < 6 ? FlaskRadius(std::max(0, Kit::FlaskTier(g_aim.el))) : 0.0f; }
	// (Dec 10, in game: the attack held reached the staff's cast but not always our button hook) the cast's own start and stop hold
	// and let go of the Catalyst Wand's stream too
	void CatalystCast(bool a_left, bool a_on)
	{
		if (!a_on) { g_gb.held = false; return; }
		if (FlaskHeld(a_left) == 6) GauntletPress(a_left);
	}
	void DevGauntletHold(bool a_on, bool a_left) { if (a_on) GauntletPress(a_left); else g_gb.held = false; }
	// ---- (Noah: "make the mutagen staff just like a quarter staff ... give it the quarterstaff animations. And make it cast a
	// 2-second laser beam that pierces and is an element for each of the vials"; "holding block should fire the beam and heavy
	// attack should throw flasks cycling through each flask"; "next vial each beam"; the look: "Dwarven Quarterstaff")
	namespace
	{
		struct MutagenQs { bool block = false; float beam = 0, cool = 0, tick = 0, burst = 0; int el = 0, throwEl = 0, beamEl = -1; };
		MutagenQs g_mq;
		constexpr std::uint64_t kMqLoop = 0x6A07B0A2ull;
		[[maybe_unused]] RE::NiPoint3 MutagenTip(RE::PlayerCharacter* a_p)
		{
			auto* cam = RE::PlayerCamera::GetSingleton();
			const bool first = cam && cam->IsInFirstPerson();
			RE::NiPoint3 fwd{ 0, 1, 0 };
			if (cam && cam->cameraRoot) { const auto& m = cam->cameraRoot->world.rotate; fwd = { m.entry[0][1], m.entry[1][1], m.entry[2][1] }; fwd.Unitize(); }
			if (auto* root = a_p->Get3D(first)) {
				if (auto* n = root->GetObjectByName("WEAPON")) {
					const auto at = n->world.translate;
					if (at.GetDistance(a_p->GetPosition()) < 300.0f) return at + fwd * 35.0f;
				}
			}
			return Gun::SwingFrom();
		}
		[[maybe_unused]] void MutagenBeamStop()
		{
			if (g_mq.beam > 0 || g_mq.beamEl >= 0) { Audio::LoopStop(kMqLoop, 250); Gun::GauntletBeamOff(); }
			g_mq.beam = 0, g_mq.beamEl = -1;
		}
	}
	bool MutagenInHand()
	{
		auto* p = RE::PlayerCharacter::GetSingleton();
		return p && p->AsActorState()->IsWeaponDrawn() && FlaskHeld(false) == 6;
	}
	void MutagenLook()
	{
		// (Noah, Dec 10, 22:18: the scythe scrapped - his pick the Catalyst Wand, "One hand, spell in other") Skyrim's staff record, its
		// held cast Skyrim's staff cast (tools/gen_esp.py); our model (tools/catalystwand.py), our stream (GauntletBeam.inl)
		auto* mut = FlaskItem(6) ? FlaskItem(6)->As<RE::TESObjectWEAP>() : nullptr;
		if (!mut) return;
		logger::info("alchemist: the Catalyst Wand - held like a staff, one hand ({})", mut->GetModel() ? mut->GetModel() : "?");
	}
	void MutagenBlock(bool a_down) { g_mq.block = a_down; }
	// (Dec 10: the flasks are gone - the pistol's block button and its swing throw nothing now; its beam is the attack held)
	void MutagenPower() {}
	void TickMutagen(float) { g_mq.block = false; }
	// (Noah: "hold it in my left or right hand with an underhand throwing animation ... it should feel like a weapon") the
	// hand's attack: the arm swings it underhand and lets it go at the top of the swing; a breath between throws
	void FlaskAttack(bool a_left)
	{
		const int el = FlaskHeld(a_left);
		if (el < 0 || Gun::Throwing()) return;
		// (Noah, 2026-11-11: "all the weapons/ wonders are usable for all classes. So people can mix and match their own builds
		// with the loot available") the flasks and the Flask Lock Pistol answer to anyone
		if (el == 6) { GauntletPress(a_left); return; }   // (Noah: the Mutagen Gauntlet's beam - held, not thrown)
		// (Noah, Dec 9: "Own cooldowns", "Quick throw only") pressed: thrown at once, straight where you look, if its own recharge is
		// done (5-10 s, shorter each tier)
		if (el >= 0 && el < 6) {
			float& c = g_flaskCools[el];
			if (c > 0) {
				auto* it = FlaskItem(el);
				Hud::Hint(fmt::format("{} is recharging ({:.0f} s)", it && it->GetName() ? it->GetName() : "The flask", std::ceil(c)), 1.2f);
				return;
			}
			c = FlaskRecharge(el, std::max(0, Kit::FlaskTier(el)));
			g_throwAt = std::chrono::steady_clock::now();
			Gun::StartThrow(a_left, [el, a_left]() { ThrowFlaskEl(el, a_left); });
			return;
		}
		float& cool = el == 6 ? g_philCool : g_flaskCool;
		if (cool > 0) {
			if (el == 6) Hud::Hint(fmt::format("The Catalyst Wand is recharging ({:.0f} s)", std::ceil(cool)), 1.5f);
			return;
		}
		cool = el == 6 ? 30.0f :   /* (Noah: the Mutagen Gauntlet "once every 30s") */ 0.9f * (Kit::ArmourTier(coffer::kAlchemist) >= 1 ? 0.85f : 1.0f);
		g_throwAt = std::chrono::steady_clock::now();
		// (Noah: the flasks' own synthesized sounds "really toony") the throw makes no sound of its own: the impact carries it
		Gun::StartThrow(a_left, [el, a_left]() { ThrowFlaskEl(el, a_left); });
	}
	// (Noah: "an item that you actually throw") a flask that leaves your pack was used (its hotkey, or Use in the pack): it is
	// thrown and put back - an Alchemist's flasks never run out, a breath between throws (the Philosopher's Flask twelve seconds)
	// (Noah: "the claws are still facing the wrong way. The blade part of the claws should be facing away from the player") the
	// claws' own model turned round in first person - the right hand's, the left's: degrees about x, y, z (dev: clawrot)
	namespace
	{
		// (Noah, after "clawrot 180 0 180" live: "nice, but the only one that's not looking correct is the Daedric claws")
		RE::NiPoint3 g_clawRot{ 180.0f, 0.0f, 180.0f };     // first person
		RE::NiPoint3 g_clawRot3{ 180.0f, 0.0f, 180.0f };    // third person
		bool         g_clawRotOn = true;
		// one claw's own turn in place of the above, in the right hand (Animated Armoury's left Daedric claw - the Cinderclaws'
		// left - sat "upside down under my palm" ... "its only when i equip the left one on my right hand"): its NewArmoury.esp
		// id -> degrees (dev: clawform <hex id> x y z)
		std::unordered_map<RE::FormID, RE::NiPoint3> g_clawForm{ { 0x19AAE8, { 180.0f, 0.0f, 0.0f } } };
	}
	void DevClawForm(RE::FormID a_local, float a_x, float a_y, float a_z)
	{
		g_clawForm[a_local & 0xFFFFFF] = { a_x, a_y, a_z };
		logger::info("dev: clawform {:06X} {:.0f} {:.0f} {:.0f}", a_local & 0xFFFFFF, a_x, a_y, a_z);
	}
	void DevClawRot(float a_x, float a_y, float a_z, bool a_on, bool a_third)
	{
		(a_third ? g_clawRot3 : g_clawRot) = { a_x, a_y, a_z }, g_clawRotOn = a_on;
		logger::info("dev: clawrot {} {:.0f} {:.0f} {:.0f}", a_on ? "on" : "off", a_x, a_y, a_z);
	}
	void TickClaws()
	{
		auto* p = RE::PlayerCharacter::GetSingleton();
		auto* cam = RE::PlayerCamera::GetSingleton();
		if (!p || !cam || !p->Is3DLoaded()) return;
		static RE::BGSKeyword* claw = RE::TESDataHandler::GetSingleton()->LookupForm<RE::BGSKeyword>(0x19AAB4, "NewArmoury.esp");
		if (!claw) return;
		// (each claw's model: how it sat before, and how we left it - Noah: the Stormtalons "upside down and the blades facing the
		// wrong direction", the very turn that set them right live: a model made where an older claw's had been was handed that
		// one's old seat. A model whose turn isn't the one we left is taken as it now sits)
		struct Seat { RE::NiMatrix3 orig, applied; };
		static std::unordered_map<RE::NiAVObject*, Seat> was;
		if (was.size() > 64) was.clear();
		for (const bool third : { false, true }) {
		auto* root = p->Get3D(!third);
		if (!root) continue;
		const RE::NiPoint3 rot = third ? g_clawRot3 : g_clawRot;
		for (const bool left : { false, true }) {
			auto* o = p->GetEquippedObject(left);
			auto* w = o ? o->As<RE::TESObjectWEAP>() : nullptr;
			if (!w || !w->HasKeyword(claw)) continue;
			auto* node = root->GetObjectByName(left ? "SHIELD" : "WEAPON");
			auto* nn = node ? node->AsNode() : nullptr;
			if (!nn) continue;
			RE::NiPoint3 r = rot;
			if (!left && w->GetFile(0) && w->GetFile(0)->GetFilename() == "NewArmoury.esp") {
				if (auto f = g_clawForm.find(w->GetLocalFormID()); f != g_clawForm.end()) r = f->second;
			}
			for (auto& ch : nn->GetChildren()) {
				if (!ch) continue;
				auto [it, fresh] = was.try_emplace(ch.get(), Seat{ ch->local.rotate, ch->local.rotate });
				auto same = [](const RE::NiMatrix3& a, const RE::NiMatrix3& b) {
					for (int i = 0; i < 3; ++i) for (int j = 0; j < 3; ++j) if (std::abs(a.entry[i][j] - b.entry[i][j]) > 1e-3f) return false;
					return true;
				};
				if (!fresh && !same(ch->local.rotate, it->second.applied)) it->second.orig = ch->local.rotate;
				RE::NiMatrix3 turn;
				const float d = 0.0174533f;
				turn.SetEulerAnglesXYZ(r.x * d, r.y * d, r.z * d);
				ch->local.rotate = g_clawRotOn ? it->second.orig * turn : it->second.orig;
				it->second.applied = ch->local.rotate;
			}
		}
		}
	}
	// (Noah, Dec 5) what sits in the hand, set right each frame: "the flasks sometimes are held upside down" - in first person the
	// dagger's hold raised the bottle over the fist (in third person it hangs below it, as it should): there it is turned over; and
	// "the hand placement on the scythe should be further down the handle" - the Shadowflame Scythe slid up through the hands
	namespace
	{
		// (in first person the right hand's rest held the bottle belly up and cork down, the left's belly down below the fist, out of
		// sight) both stood upright - the right turned over - and held by the belly, the cork up out of the fist, in view
		RE::NiPoint3 g_flaskTurn1st[2]{ { 180.0f, 0.0f, 0.0f }, { 0.0f, 0.0f, 0.0f } };   // (right, left: degrees about x, y, z - dev: flaskrot)
		float        g_flaskGrip = 9.5f;   // (how far down the bottle the fist closes, from its neck - dev: flaskrot's fifth)
		float        g_scytheSlide = 24.0f;   // (units up the haft - dev: scytheslide)
		struct HeldSeat { RE::NiMatrix3 origR, appliedR; RE::NiPoint3 origT, appliedT; };
		std::unordered_map<RE::NiAVObject*, HeldSeat> g_heldSeats;
	}
	void DevFlaskRot(bool a_left, float a_x, float a_y, float a_z, float a_grip) { g_flaskTurn1st[a_left ? 1 : 0] = { a_x, a_y, a_z }; if (a_grip > -900.0f) g_flaskGrip = a_grip; logger::info("dev: flaskrot {} {:.0f} {:.0f} {:.0f} grip {:.1f}", a_left ? "left" : "right", a_x, a_y, a_z, g_flaskGrip); }
	void DevScytheSlide(float a_units) { g_scytheSlide = a_units; logger::info("dev: scytheslide {:.1f}", a_units); }
	void TickHeldSeats()
	{
		auto* p = RE::PlayerCharacter::GetSingleton();
		if (!p || !p->Is3DLoaded()) return;
		if (g_heldSeats.size() > 64) g_heldSeats.clear();
		auto same = [](const RE::NiMatrix3& a, const RE::NiMatrix3& b) {
			for (int i = 0; i < 3; ++i) for (int j = 0; j < 3; ++j) if (std::abs(a.entry[i][j] - b.entry[i][j]) > 1e-3f) return false;
			return true;
		};
		for (const bool first : { true, false }) {
			auto* root = p->Get3D(first);
			if (!root) continue;
			for (const bool left : { false, true }) {
				auto* o = p->GetEquippedObject(left);
				const int  el = o ? FlaskHeld(left) : -1;
				const bool flask = first && el >= 0 && el < 6;
				const bool scythe = false;   // (Dec 7: the scythe is gone - the sickle sits in the hand as it is made)
				if (!flask && !scythe) continue;
				auto* node = root->GetObjectByName(left ? "SHIELD" : "WEAPON");
				auto* nn = node ? node->AsNode() : nullptr;
				if (!nn) continue;
				for (auto& ch : nn->GetChildren()) {
					if (!ch) continue;
					auto [it, fresh] = g_heldSeats.try_emplace(ch.get(), HeldSeat{ ch->local.rotate, ch->local.rotate, ch->local.translate, ch->local.translate });
					if (!fresh && !same(ch->local.rotate, it->second.appliedR)) it->second.origR = ch->local.rotate;
					if (!fresh && ch->local.translate.GetDistance(it->second.appliedT) > 0.01f) it->second.origT = ch->local.translate;
					RE::NiMatrix3 r = it->second.origR;
					RE::NiPoint3  t = it->second.origT;
					if (flask) {
						const auto&   d = g_flaskTurn1st[left ? 1 : 0];
						RE::NiMatrix3 turn;
						turn.SetEulerAnglesXYZ(d.x * 0.0174533f, d.y * 0.0174533f, d.z * 0.0174533f);
						r = r * turn;
						t = t + r * RE::NiPoint3{ 0.0f, g_flaskGrip, 0.0f };   // (the belly, not the neck, in the fist)
					}
					if (scythe) t = t + r * RE::NiPoint3{ 0.0f, g_scytheSlide, 0.0f };   // (along the model's own +Y: up the haft)
					ch->local.rotate = r, ch->local.translate = t;
					it->second.appliedR = r, it->second.appliedT = t;
				}
			}
		}
	}
	// (Noah: the Alchemist's scythe is two-handed - "Swap by sheathing") sheathe the scythe and your flasks come to hand (the
	// ones you held last, or those you carry), ready to draw and throw; sheathe them and the scythe comes back
	namespace
	{
		RE::FormID g_lastFlask[2] = { 0, 0 };   // the flasks last in your hands: right, left
		void TickScytheSwap()
		{
			auto* p = RE::PlayerCharacter::GetSingleton();
			auto* sc = AlchemistKnife();
			static RE::WEAPON_STATE was = RE::WEAPON_STATE::kSheathed;
			if (!p || !sc || !p->Is3DLoaded() || ItemMenusOpen()) return;   // (any class: the scythe and the flasks swap for whoever holds them)
			const auto now = p->AsActorState()->GetWeaponState();
			const bool sheathedNow = now == RE::WEAPON_STATE::kSheathed && was != RE::WEAPON_STATE::kSheathed && was != RE::WEAPON_STATE::kWantToDraw;
			was = now;
			// (Noah, 2026-11-26: "when I sheath the mutagen staff ... it turns into the Shadow Flame Scythe. And then if I put it away
			// ... it gives me the Spellbound Rapier") the Flask Lock Pistol is a weapon of its own, never one of the flasks the scythe
			// swaps with - and the swap is the Alchemist's alone
			auto thrown = [](bool a_left) { const int el = FlaskHeld(a_left); return el >= 0 && el < 6 ? el : -1; };
			for (bool left : { false, true }) if (const int el = thrown(left); el >= 0) g_lastFlask[left ? 1 : 0] = FlaskItem(el)->GetFormID();
			if (!sheathedNow || Get() != 2) return;
			auto* em = RE::ActorEquipManager::GetSingleton();
			if (!em) return;
			auto* rightSlot = RE::TESForm::LookupByID<RE::BGSEquipSlot>(0x013F42);
			auto* leftSlot = RE::TESForm::LookupByID<RE::BGSEquipSlot>(0x013F43);
			if (p->GetEquippedObject(false) == sc) {
				// the scythe put away: the flasks to hand - those held last, else the ones you carry, one in each hand
				std::vector<RE::TESBoundObject*> pick;
				for (auto id : g_lastFlask) if (auto* f = RE::TESForm::LookupByID<RE::TESBoundObject>(id); f && p->GetItemCount(f) > 0 && std::find(pick.begin(), pick.end(), f) == pick.end()) pick.push_back(f);
				for (int el = 0; el < 6 && pick.size() < 2; ++el) if (auto* f = FlaskItem(el); f && p->GetItemCount(f) > 0 && std::find(pick.begin(), pick.end(), f) == pick.end()) pick.push_back(f);
				if (pick.empty()) return;
				em->UnequipObject(p, sc, nullptr, 1, nullptr, false, false, false, true);
				em->EquipObject(p, pick[0], nullptr, 1, rightSlot, false, false, false, true);
				if (pick.size() > 1) em->EquipObject(p, pick[1], nullptr, 1, leftSlot, false, false, false, true);
				logger::info("classes: the scythe sheathed - {} flask(s) to hand", pick.size());
			} else if (thrown(false) >= 0 || thrown(true) >= 0) {
				// the flasks put away: the scythe back in both hands
				if (p->GetItemCount(sc) <= 0) return;
				em->EquipObject(p, sc, nullptr, 1, nullptr, false, false, false, true);
				logger::info("classes: the flasks sheathed - the scythe to hand");
			}
		}
	}
	// (Noah: "Soulcaller's Staff": "hold the cast: souls rip out of the dead along your aim into the staff; release to throw them back
	// as a swarm of spectral wolves that hunt for 20 s")
	namespace
	{
		int g_souls = 0;
		std::unordered_set<RE::FormID> g_soulTaken;
		RE::TESNPC* SoulWolf()
		{
			// (the deep review: four of Skyrim's sight-and-sound crashes, three of them a moment after the pack came) the wolf
			// was Conjure Wolf's own - a conjured creature's body, made here with no spell and no master behind it, a thing
			// Skyrim itself never does; now Skyrim's ordinary wolf (its own factions taken off it in RaiseAlly), the conjured
			// one only if that is missing
			static RE::TESNPC* wolf = nullptr;
			if (wolf) return wolf;
			RE::TESNPC* conjured = nullptr;
			for (int i = 0; i < 64 && !conjured; ++i) {
				auto* sp = Arcana::Spell(i);
				if (!sp || std::string_view(sp->GetName()) != "Conjure Wolf") continue;
				for (auto* e : sp->effects) if (e && e->baseEffect && e->baseEffect->data.associatedForm) if (auto* n = e->baseEffect->data.associatedForm->As<RE::TESNPC>()) { conjured = n; break; }
			}
			if (auto* f = RE::TESForm::LookupByID<RE::TESNPC>(0x00023ABE); f && !f->IsSummonable()) wolf = f;   // (Skyrim's own wolf)
			if (!wolf) wolf = conjured;
			logger::info("summoner: the soul wolves are {} {:08X} (conjured kind {})", wolf ? wolf->GetName() : "none", wolf ? wolf->GetFormID() : 0, wolf && wolf->IsSummonable());
			return wolf;
		}
		// (Noah: "Each wolf needs one enemy you've killed while gathering souls") the cast held, its beam tears at the dead along
		// your aim; each of them that dies while you still hold it gives a soul (up to 8), shown under the crosshair
		std::vector<std::pair<RE::ActorHandle, float>> g_soulWolves;   // the pride: seconds since each was called
		bool IsBonelordUp(RE::Actor* a_a) { return a_a && std::ranges::any_of(g_soulWolves, [a_a](const auto& w) { return w.first.get().get() == a_a; }); }
		int g_soulPending = 0;   // a cat let go and about to be made
		// (Dec 16, his: "this wonder should also allow 2 Bonelords at once if using the summon spell bonelord but only 1 max if not from
		// the wonder") the ones the Necromancer's Bonelord spell raised: one of those beside the greatblade's own one
		std::unordered_set<RE::FormID> g_spellLords;
		// (Noah, 2026-11-19: "the spectral saber cats ... larger and have ... flaming eyes ... blue" - "each summon cost 20 souls
		// with a maximum of 3 at a time ... stronger and larger"; the cat leaps out "Instantly at 20", lasts 45 s, 1.5x a sabre
		// cat, 3x a wolf's health and damage, a Snowy sabre cat beneath the glow; at three out, the next "waits for a slot")
		// (Noah, Dec 13: the Bonelord's Greatblade - "every 20 kills a Bonelord rises to fight beside you for 20 s"; his picks: Mihail's
		// ESO Bone Colossus, already in his game, "a fire version" - Dragonfire - its fire "Tint it violet") one at a time
		constexpr int   kPack = 1;
		constexpr int   kSoulsPerCat = 20;
		// (Noah, Dec 15: "make the bone collosus last 90s and make it the normal one not the fire version")
		constexpr bool  kCatFire = false;
		constexpr float kCatSecs = 90.0f, kCatScale = 1.0f, kCatStrength = 3.0f;
		RE::TESNPC* SoulCat()
		{
			static RE::TESNPC* cat = nullptr;
			if (cat) return cat;
			cat = RE::TESDataHandler::GetSingleton()->LookupForm<RE::TESNPC>(kCatFire ? 0x8D2 : 0x8D1, "mihailesobonecolossus.esp");   // (SUMMONmihailbonecolossus - the plain one; 8D2 the Dragonfire one)
			if (!cat) cat = RE::TESForm::LookupByID<RE::TESNPC>(0x00023AB6);   // (without his mod: Skyrim's EncSabreCatSnow)
			if (!cat) cat = SoulWolf();
			logger::info("summoner: the Soulcaller's cats are {} {:08X}", cat ? cat->GetName() : "none", cat ? cat->GetFormID() : 0);
			return cat;
		}
		void SoulLook(RE::Actor* a_w, float a_secs)
		{
			// (Noah, Dec 5: purple, the robe's) the Soulcaller's own ghost glow - its shader (tools/gen_esp.py) - on the cats, the Aetherial Host and on
			// the dead its beam holds
			static auto* blue = RE::TESDataHandler::GetSingleton()->LookupForm<RE::TESEffectShader>(gen::kSoulPurple, gen::kPlugin);
			static auto* spirit = RE::TESForm::LookupByID<RE::TESEffectShader>(0x0FE68D);   // GhostWolfSpiritFXShader
			auto* fx = blue ? blue : spirit ? spirit : RE::TESDataHandler::GetSingleton()->LookupForm<RE::TESEffectShader>(gen::kSpectralShader, gen::kPlugin);
			if (fx) a_w->ApplyEffectShader(fx, a_secs);
		}
		// (Noah, 2026-11-19, a picture of a spectral sabre cat: see-through, its edges lit) a cat: the blue glow, and the body itself
		// faded so the night shows through it
		constexpr float kCatAlpha = 0.3f;   // (Noah, Dec 5: "holographic see through like a ghost" - 0.38 before)
		void CatLook(RE::Actor* a_c, float a_secs)
		{
			SoulLook(a_c, a_secs);
			a_c->SetAlpha(kCatAlpha);
			// (Noah, Nov 27 test: "the cats blue holographic effect is only visible from certain angles other angles it looks like the
			// normal cat textures" - the ghost glow is a rim, bright only edge-on) the body itself lit blue from within, from every side
			// (Dec 4: writing a body's shader glow colour broke Skyrim's heap at the Tablet - see Tablet's RarityLight; the cat keeps its
			// blue spectral shader and its fade, its shaders are no longer written into)
		}
		// the eyes: a small blue flame in each socket, hung on the head's bone so it turns with the head. Where the sockets are
		// is said in the cat's own terms - ahead of the head bone, above it, to each side, at a sabre cat's size - and turned
		// into the bone's own once, as the flames go on (dev: eyes <ahead> <up> <side> moves them on every cat out)
		RE::NiPoint3 g_eye{ 1.4f, 0.6f, 0.0f };   // (on the eye bones: ahead of the eyeball's centre, above it, outward)
		RE::NiNode* FindNode(RE::NiAVObject* a_o, std::string_view a_part)
		{
			auto* n = a_o ? a_o->AsNode() : nullptr;
			if (!n) return nullptr;
			if (n->name.c_str() && std::string_view(n->name.c_str()).find(a_part) != std::string_view::npos) return n;
			for (auto& c : n->GetChildren()) if (auto* h = FindNode(c.get(), a_part)) return h;
			return nullptr;
		}
		RE::NiNode* HeadNode(RE::NiAVObject* a_o)
		{
			auto* n = a_o ? a_o->AsNode() : nullptr;
			if (!n) return nullptr;
			std::string nm(n->name.c_str() ? n->name.c_str() : "");
			std::transform(nm.begin(), nm.end(), nm.begin(), ::tolower);
			if (nm.find("head") != std::string::npos && nm.find("track") == std::string::npos && nm.find("neck") == std::string::npos && nm.find("ik") == std::string::npos) return n;
			for (auto& c : n->GetChildren()) if (auto* h = HeadNode(c.get())) return h;
			return nullptr;
		}
		void EyeFlames(RE::Actor* a_c)
		{
			// (Noah, 2026-11-20: "I also want the blue flame in the eyes of the cats to be removed so it's just the ghostly looking
			// design") no flames: the cats are the ghost glow alone
			if (a_c) return;
			auto* root = a_c ? a_c->Get3D() : nullptr;
			// (Noah: "the flaming eyeballs were not on the model's eye socket ... they were floating") a sabre cat has a bone for each
			// eye ("Sabrecat_Head [LEye]" / "[REye]", at the eyeball's centre, +y looking out): each flame hangs on its own
			auto* le = FindNode(root, "[LEye]");
			auto* re = FindNode(root, "[REye]");
			if (le && re) {
				int side = -1;
				for (auto* eye : { le, re }) {
					for (int i = static_cast<int>(eye->GetChildren().size()) - 1; i >= 0; --i) {
						auto& ch = eye->GetChildren()[i];
						if (ch && ch->name == "COA_EyeFlame") eye->DetachChildAt(i);
					}
					auto fl = Gun::LoadModel("CurseOfAlduin\\fx\\eyeflame_blue.nif");
					if (!fl) return;
					fl->name = "COA_EyeFlame";
					fl->local.translate = { g_eye.z * side, g_eye.x, g_eye.y };
					for (int r = 0; r < 3; ++r) for (int q = 0; q < 3; ++q) fl->local.rotate.entry[r][q] = r == q ? 1.0f : 0.0f;
					fl->local.scale = 0.75f;
					eye->AttachChild(fl.get(), true);
					RE::NiUpdateData ud;
					fl->Update(ud);
					side = -side;
				}
				static int said = 0;
				if (said++ < 4) logger::info("summoner: blue flames on the eye bones of {:08X}", a_c->GetFormID());
				return;
			}
			auto* head = HeadNode(root);
			if (!head) { logger::warn("summoner: no head bone found on {:08X} - no eye flames", a_c ? a_c->GetFormID() : 0); return; }
			for (int i = static_cast<int>(head->GetChildren().size()) - 1; i >= 0; --i) {   // (flames hung before - a retune)
				auto& ch = head->GetChildren()[i];
				if (ch && ch->name == "COA_EyeFlame") head->DetachChildAt(i);
			}
			const float z = a_c->GetAngleZ(), sc = a_c->GetScale();
			const RE::NiPoint3 fwd{ std::sin(z), std::cos(z), 0.0f }, right{ std::cos(z), -std::sin(z), 0.0f }, up{ 0.0f, 0.0f, 1.0f };
			const auto inv = head->world.rotate.Transpose();
			for (int side : { -1, 1 }) {
				auto fl = Gun::LoadModel("CurseOfAlduin\\fx\\eyeflame_blue.nif");
				if (!fl) return;
				const RE::NiPoint3 w = head->world.translate + (fwd * g_eye.x + up * g_eye.y + right * (g_eye.z * side)) * sc;
				fl->name = "COA_EyeFlame";
				fl->local.translate = (inv * (w - head->world.translate)) / std::max(0.01f, head->world.scale);
				fl->local.rotate = inv;
				fl->local.scale = 1.0f;
				head->AttachChild(fl.get(), true);
				RE::NiUpdateData ud;
				fl->Update(ud);
			}
			static int said = 0;
			if (said++ < 4) logger::info("summoner: blue flames in the eyes of {:08X} (on its {})", a_c->GetFormID(), head->name.c_str());
		}
		void CallCat(RE::PlayerCharacter* p, bool a_spell)
		{
			auto* base = SoulCat();
			if (!base) return;
			const float hp = Director::RoundHealth() * gen::kRounds.hpScale * 1.5f * kCatStrength;
			// its bite three times a wolf's: Skyrim's wolf's and the cat's own unarmed damage weighed
			float dmg = kCatStrength;
			if (auto* wolf = SoulWolf(); wolf && wolf->race && base->race && base->race->data.unarmedDamage > 0.0f) dmg = kCatStrength * wolf->race->data.unarmedDamage / base->race->data.unarmedDamage;
			const float z = p->GetAngleZ();
			// (Dec 13 on film: the Bone Colossus rising 2.4 m off, its portal and flames filled the whole view blue - it rises 7 m ahead)
			const RE::NiPoint3 at = Gun::SummonFloor(p->GetPosition() + RE::NiPoint3{ std::sin(z) * 500.0f, std::cos(z) * 500.0f, 60.0f });   // (Dec 23: on the floor there, never in the air over a slope)
			if (!a_spell) ++g_soulPending;
			// (Noah, Nov 27 final: "the spectral cat should spawn from skyrims purple portals") Skyrim's own conjuring portal opens
			// first, and the cat steps out of it as it turns
			// (Noah, Nov 27 test: "no purple spawn portal for the cat" - set off as a burst with no lifetime, it was gone the frame it came)
			// laid on the ground for 2.5 s with its own animation set going
			auto who = std::make_shared<RE::ActorHandle>();
			Gun::GraveRise(at, 1.8f, [who] { return who->get().get(); });   // (Dec 22: out of the split ground, as the six)
			Gun::BlastSound("giantslam", at, 0.8f);   // (the Bonelord heaves up out of the ground)
			Tasks::Later(0.15f, [base, at, hp, dmg, a_spell, who] {
				if (!a_spell) g_soulPending = std::max(0, g_soulPending - 1);
				auto* pc = RE::PlayerCharacter::GetSingleton();
				if (!pc || pc->IsDead()) return;
				if (auto* c = RaiseAlly(pc, base, at, kCatSecs, hp, 12)) {
					*who = c->GetHandle();
					c->SetScale(kCatScale);
					c->AsActorValueOwner()->SetActorValue(RE::ActorValue::kAttackDamageMult, kCatStrength);   // (its own blows, three times their weight)
					g_soulWolves.push_back({ c->GetHandle(), 0.0f });
					if (a_spell) g_spellLords.insert(c->GetFormID());
					logger::info("summoner: the Bonelord rises ({:.0f} health, bite x{:.2f}, {} out)", hp, dmg, g_soulWolves.size());
				}
			});
			Gun::BlastSound("lightmassive", p->GetPosition(), 0.6f);
		}
		// (Dec 23: the summon slots) the spell's own Bonelord: is it still standing, and sent back when its place is wanted
		bool SpellLordUp()
		{
			return std::ranges::any_of(g_soulWolves, [](const auto& e) { auto w = e.first.get(); return w && !w->IsDead() && !w->IsDisabled() && g_spellLords.contains(w->GetFormID()); });
		}
		void EndSpellLord()
		{
			for (auto& [h, age] : g_soulWolves) if (auto w = h.get(); w && !w->IsDead() && !w->IsDisabled() && g_spellLords.contains(w->GetFormID())) EndThrall(w.get());
		}
		void TickSoulcaller(float a_delta);
	}
	// (Dec 13) each kill made with the Bonelord's Greatblade in hand counts toward the next Bonelord (20)
	void GreatbladeKill(RE::Actor* a_dying)
	{
		auto* p = RE::PlayerCharacter::GetSingleton();
		auto* sc = Soulcaller();
		if (!p || !sc || p->GetEquippedObject(false) != sc || g_souls >= kSoulsPerCat) return;
		++g_souls;
		Gun::Motes(6, a_dying->GetPosition(), 0.5f, 1.0f);
		logger::info("greatblade: {} of {} kills toward the Bonelord", g_souls, kSoulsPerCat);
	}
	namespace {
		void TickSoulcaller(float a_delta)
		{
			auto* p = RE::PlayerCharacter::GetSingleton();
			auto* sc = Soulcaller();
			if (!p || !sc || !p->Is3DLoaded()) return;
			// each cat's glow and eyes put on once its body is in, a frame apart from the next cat's (never all at once)
			static float stagger = 0;
			stagger = std::max(0.0f, stagger - a_delta);
			for (auto& [h, age] : g_soulWolves) {
				const bool fresh = age < 0.5f;
				age += a_delta;
				auto w = h.get();
				if (!w || w->IsDead() || !w->Is3DLoaded() || !w->Get3D()) continue;
				if (fresh && age >= 0.5f) {
					if (stagger > 0.0f) { age = 0.49f; continue; }
					stagger = 0.05f;
				}
				// (his pick, its fire "Tint it violet") every effect on its body - its flame cloak, its burning bones - turned the robe's
				// violet, again each half second as new flames come on; its bones themselves untouched
				// (Dec 13 in game: its flames stayed red - Skyrim's fire takes its colour from a ramp, not the base colour) every effect on
				// its body laid on our violet fire ramp (textures\CurseOfAlduin\fx\pal_purple.dds), its flames kept; each shape only once
				// (Noah, Dec 13, 21:50 - its fireballs' bursts stayed orange; his pick "Our violet shadow fire and it should apply to all the
				// flame effects, the ones on the body and the spiral when it charges an attack") each fireball it throws is put out the moment
				// it leaves the hand - no burst, no orange fire on the struck - and our own Shadow Fireball flies on in its place along the
				// same line: violet shadowfire (shadowfireball.nif), bursting in shadowfire 3 m round (burst_shadowfire.nif), a third of a
				// zombie's health and the Shadowburn to each. Its body's flames and its charging spiral: our violet ramp, ten times a second.
				static float shotT = 0;
				static std::unordered_set<RE::FormID> putOut;
				if (kCatFire && (shotT -= a_delta) <= 0.0f) {
					shotT = 0.1f;
					Gun::TintPal(w->Get3D(), "textures\\CurseOfAlduin\\fx\\pal_purple.dds", false);
					// (Dec 13, 22:28 - the ramp swap never showed on its fire) what wears it: every effect shader Skyrim lays over its body (a
					// burning membrane is coloured by its own record, not a ramp) put out and our Shadowburn's violet fire laid on in its
					// place; each art it carries and each effect shape on it logged once, so what still burns orange can be named
					if (auto* pl = RE::ProcessLists::GetSingleton()) {
						static auto* violet = RE::TESDataHandler::GetSingleton()->LookupForm<RE::TESEffectShader>(gen::kShadowburnShader, gen::kPlugin);
						static std::unordered_set<std::string> told;
						bool wearsOurs = false, swapped = false;
						pl->ForEachShaderEffect([&](RE::ShaderReferenceEffect* e) {
							if (!e || e->finished || e->target.get().get() != w.get()) return RE::BSContainer::ForEachResult::kContinue;
							if (e->effectData == violet) { wearsOurs = true; return RE::BSContainer::ForEachResult::kContinue; }
							if (e->effectData && told.insert(fmt::format("shader {:08X}", e->effectData->GetFormID())).second)
								logger::info("bonelord: wears effect shader {:08X} '{}' - put out, our violet fire in its place", e->effectData->GetFormID(), e->effectData->GetFormEditorID());
							e->finished = true, e->lifetime = 0.0f, swapped = true;
							return RE::BSContainer::ForEachResult::kContinue;
						});
						if (violet && (!wearsOurs || swapped)) w->ApplyEffectShader(violet, kCatSecs, nullptr, false, false, nullptr, false);
						pl->ForEachModelEffect([&](RE::ModelReferenceEffect* e) {
							if (e && e->target.get().get() == w.get() && e->artObject)
								if (told.insert(fmt::format("art {:08X}", e->artObject->GetFormID())).second)
									logger::info("bonelord: carries art {:08X} '{}'", e->artObject->GetFormID(), e->artObject->GetModel());
							return RE::BSContainer::ForEachResult::kContinue;
						});
						if (auto* r3 = w->Get3D()) RE::BSVisit::TraverseScenegraphGeometries(r3, [&](RE::BSGeometry* g) {
							auto* ep = netimmerse_cast<RE::BSEffectShaderProperty*>(g->GetGeometryRuntimeData().shaderProperty.get());
							auto* m = ep ? static_cast<RE::BSEffectShaderMaterial*>(ep->material) : nullptr;
							if (m && told.insert(std::string("shape ") + g->name.c_str()).second)
								logger::info("bonelord: effect shape '{}' ({}) texture {} ramp {} palette {} colour {:.2f},{:.2f},{:.2f}", g->name.c_str(), g->GetRTTI() ? g->GetRTTI()->name : "?",
									m->sourceTexturePath.c_str(), m->greyscaleTexturePath.c_str(), ep->flags.any(RE::BSShaderProperty::EShaderPropertyFlag::kGrayscaleToPaletteColor),
									m->baseColor.red, m->baseColor.green, m->baseColor.blue);
							return RE::BSVisit::BSVisitControl::kContinue;
						});
					}
					struct Shot { RE::NiPoint3 at, dir; };
					std::vector<Shot> shots;
					if (auto* mgr = RE::Projectile::Manager::GetSingleton()) {
						RE::BSSpinLockGuard lock(mgr->projectileLock);
						for (auto* list : { &mgr->limited, &mgr->unlimited, &mgr->pending })
							for (auto& ph : *list) {
								auto pr = ph.get();
								if (!pr || pr->GetProjectileRuntimeData().shooter.get().get() != w.get() || !putOut.insert(pr->GetFormID()).second) continue;
								auto& rd = pr->GetProjectileRuntimeData();
								RE::NiPoint3 d = rd.linearVelocity;
								if (d.Length() < 1.0f) d = rd.velocity;
								if (d.Length() < 1.0f) continue;
								d.Unitize();
								rd.explosion = nullptr;                     // (its own burst: never)
								rd.range = std::max(1.0f, rd.distanceMoved);  // (its flight ends here)
								if (auto* r3 = pr->Get3D()) r3->SetAppCulled(true);
								shots.push_back({ pr->GetPosition(), d });
							}
						if (putOut.size() > 256) putOut.clear();
					}
					for (auto& sh : shots) {
						Gun::SlashSpec sl;
						sl.model = "CurseOfAlduin\\fx\\shadowfireball.nif";
						sl.from = sh.at, sl.dir = sh.dir, sl.keepFrom = true, sl.roll = 0.0f, sl.keepRoll = true;
						sl.speed = 1500.0f, sl.range = 3000.0f, sl.radius = 80.0f;
						sl.bolt = true, sl.stopOnHit = true, sl.throughWorld = false, sl.scale = 1.4f, sl.shatter = 0.0f;
						sl.damage = 0.0f, sl.share = 0.0f;
						sl.onBurst = [](const RE::NiPoint3& at) {
							Gun::QueueFx("CurseOfAlduin\\fx\\burst_shadowfire.nif", at, 1.0f, 0.0f, 1.2f, false);
							Gun::AreaHurt(at, 210.0f, 0.33f, "");
							for (auto* f : NearFoes(at, 210.0f, 12)) if (f && !f->IsDead()) Shadowburn(f, 3);
						};
						Gun::Slash(sl);
						if (static int said = 0; said++ < 6) logger::info("summoner: the Bonelord's fireball put out - a Shadow Fireball flies in its place");
					}
				}
			}
			for (auto& [h, age] : g_soulWolves) {
				auto w = h.get();
				if (w && !w->IsDead() && !w->IsDisabled() && age >= kCatSecs) EndThrall(w.get());
			}
			std::erase_if(g_soulWolves, [](const auto& e) { auto w = e.first.get(); return !w || w->IsDisabled() || w->IsDead(); });
			// a cat for every 20 souls, the moment the 20th is taken - or, with three out, the moment a place frees
			if (g_souls >= kSoulsPerCat) {
				static bool toldFull = false;
				const int wonderOut = static_cast<int>(std::count_if(g_soulWolves.begin(), g_soulWolves.end(), [](const auto& e) { auto w = e.first.get(); return !w || !g_spellLords.contains(w->GetFormID()); }));
				if (wonderOut + g_soulPending < kPack) {
					g_souls -= kSoulsPerCat;

					toldFull = false;
					CallCat(p, false);
				} else if (!std::exchange(toldFull, true)) {
					Hud::Banner("THE BONELORD STILL STANDS - THE NEXT WAITS", 2.0f);   // (Noah, Dec 13: "only one colossus at a time")
				}
			}
			auto* c = p->GetMagicCaster(RE::MagicSystem::CastingSource::kRightHand);
			const bool inHand = p->GetEquippedObject(false) == sc && p->AsActorState()->IsWeaponDrawn();
			// (Noah, Nov 27 test: "No mana usage" - the held beam is a concentration cast, whose caster stands in states past "casting")
			// any state of the staff's own cast but idle, ready or let go counts
			const auto cst = c ? c->state.get() : RE::MagicCaster::State::kNone;
			const bool casting = inHand && c && c->currentSpell && c->currentSpell == sc->formEnchanting &&
			                     (cst == RE::MagicCaster::State::kCasting || cst == RE::MagicCaster::State::kCharging || cst == RE::MagicCaster::State::kUnk07 ||
			                      cst == RE::MagicCaster::State::kUnk04 || cst == RE::MagicCaster::State::kUnk02 || cst == RE::MagicCaster::State::kUnk01);
			if (inHand && c && c->currentSpell == sc->formEnchanting) if (static int said = 0; said++ < 6) logger::info("soulcaller: its cast in state {}", static_cast<int>(cst));
			{
				std::scoped_lock l(Hud::Lock());
				auto& h = Hud::Edit();
				h.souls = inHand && (casting || g_souls > 0) ? g_souls : -1, h.soulsMax = kSoulsPerCat;
			}
			static float tick = 0;
			{   // (his Sounds tab) the soul beam: its start, its hum while held, its let-go
				static bool wasCast = false;
				if (casting && !wasCast) Audio::Ui(gen::Sound::sx_soulcaller_beam_start, 0.8f), Audio::LoopStart(7109, gen::Sound::sx_soulcaller_beam_loop, p), Audio::LoopVolume(7109, 0.6f);
				else if (!casting && wasCast) Audio::LoopStop(7109, 250), Audio::Ui(gen::Sound::sx_soulcaller_beam_end, 0.7f);
				wasCast = casting;
			}
			if (casting) {
				// (Noah, Nov 27 final: "the beam should cost mana") the beam drains magicka while it runs, and stops when there's none
				if (auto* av = p->AsActorValueOwner(); av) {
					const float cost = 12.0f * a_delta;
					if (av->GetActorValue(RE::ActorValue::kMagicka) < cost + 0.5f) {
						if (c) c->InterruptCast(false);
						static auto told = std::chrono::steady_clock::now() - std::chrono::seconds(10);
						if (std::chrono::steady_clock::now() - told > std::chrono::seconds(3)) { told = std::chrono::steady_clock::now(); Hud::Hint("Out of magicka", 1.5f); }
						return;
					}
					av->DamageActorValue(RE::ActorValue::kMagicka, cost);
				}
				// a soul for each of the dead the beam touched that has died since (twenty make a cat)
				for (auto it = g_soulTaken.begin(); it != g_soulTaken.end();) {
					auto* f = RE::TESForm::LookupByID<RE::Actor>(*it);
					if (!f || f->IsDeleted() || f->IsDisabled()) { it = g_soulTaken.erase(it); continue; }
					if (f->IsDead()) {
						if (g_souls < kSoulsPerCat) {
							++g_souls;
							Gun::Motes(6, f->GetPosition(), 0.5f, 1.0f);
							Gun::LightningArc(f->GetPosition() + RE::NiPoint3{ 0, 0, 70.0f }, Gun::SwingFrom(), 0.0f);
							Audio::Mine(gen::Sound::sx_soulcaller_soul_gain, f->GetPosition(), 0.7f);   // (his Sounds tab: a soul gained)
						}
						it = g_soulTaken.erase(it);
						continue;
					}
					++it;
				}
				if ((tick -= a_delta) > 0) return;
				tick = 0.25f;
				const RE::NiPoint3 from = Gun::SwingFrom(), dir = Gun::SwingDir();
				for (auto* f : Gun::LineHurt(from, from + dir * 1500.0f, 80.0f, 0.05f * UpgradeMult(kWonderUps))) {
					if (g_soulTaken.size() < 64 && g_soulTaken.insert(f->GetFormID()).second) SoulLook(f, 1.2f);
				}
				return;
			}
			tick = 0;
			g_soulTaken.clear();
		}
	}
	// (the Summoner's secret, "The Ghost Pride") a spectral sabre cat of the staff's kind: an ally at your side, or a shy one that
	// keeps to itself (no fight in it, untouchable) for you to calm
	RE::Actor* SpiritCat(const RE::NiPoint3& a_at, bool a_ally, float a_seconds)
	{
		auto* p = RE::PlayerCharacter::GetSingleton();
		auto* base = SoulCat();
		if (!p || !base || !p->GetParentCell()) return nullptr;
		RE::Actor* c = nullptr;
		if (a_ally) {
			c = RaiseAlly(p, base, a_at, a_seconds, Director::RoundHealth() * gen::kRounds.hpScale * 1.5f * kCatStrength, 12);
		} else {
			auto ref = p->PlaceObjectAtMe(base, false);
			c = ref ? ref->As<RE::Actor>() : nullptr;
			if (!c) return nullptr;
			c->SetPosition(a_at, true);
			for (const auto& fr : base->factions) if (fr.faction) c->RemoveFromFaction(fr.faction);
			if (auto* pf = PlayerFaction()) c->AddToFaction(pf, 0);
			// (the test: a shy cat mauled Noah for 108) no fight in it at all: unaggressive, cowardly, and its blows harmless
			auto* av = c->AsActorValueOwner();
			av->SetActorValue(RE::ActorValue::kAggression, 0.0f);
			// (Noah, 2026-11-21: "running away even when I'm sneaking up to them") never cowardly: a cowardly one fled the moment it
			// saw you, sneaking or not - it's src/Eggs.cpp that sends it off, and only when you come at it upright
			av->SetActorValue(RE::ActorValue::kConfidence, 3.0f);
			av->SetActorValue(RE::ActorValue::kAttackDamageMult, 0.0f);
			EndCombat(c);
			Console(c, "SetGhost 1");
		}
		if (!c) return nullptr;
		c->SetScale(kCatScale);
		Tasks::Later(0.6f, [h = c->GetHandle(), a_seconds] {
			if (auto a = h.get(); a && a->Get3D()) {
				CatLook(a.get(), std::min(a_seconds, 3600.0f));
				EyeFlames(a.get());
			}
		});
		return c;
	}
	void SetEyeFlames(float a_ahead, float a_up, float a_side)
	{
		g_eye = { a_ahead, a_up, a_side };
		for (auto& [h, age] : g_soulWolves) if (auto w = h.get(); w && w->Get3D()) EyeFlames(w.get());
		logger::info("summoner: eye flames now {:.1f} ahead, {:.1f} up, {:.1f} to each side", a_ahead, a_up, a_side);
	}

	namespace
	{
#include "ClassMoves.inl"
	}
	// (Dec 10, 22:18: the Shadowflame Scythe scrapped - "scratch the whole scythe with their abilities"; the wonder is the Catalyst Wand,
	// whose stream is GauntletBeam.inl) never in hand now: its swings' moves (ClassMoves.inl ReaperSwing) go unused
	bool ScytheInHand() { return false; }
	void ScytheSwing(bool a_power) { ReaperSwing(a_power); }
	// (dev: specialready) the held class weapon's Special one kill from charged - for filming it without 25 kills first
	void DevSpecialReady() { for (auto& k : g_moveKills) k = 24; logger::info("dev: every Special one kill from charged"); }
	void DevAcidSlash(int a_look) { g_acidSlashLook = std::clamp(a_look, 0, 1); logger::info("dev: acid slash look {}", g_acidSlashLook); }
	// (dev: flasklook <slot> <look>) one of the flask's looks from Skyrim's own effects, for his pick from the clips
	void DevFlaskLook(int a_el, int a_look)
	{
		if (a_el < 0 || a_el > 5) return;
		g_flaskLook[a_el] = std::clamp(a_look, 0, kFlaskLooks[a_el] - 1);
		logger::info("dev: {} look {}", kFlaskKey[a_el], g_flaskLook[a_el]);
	}
	namespace
	{
		// (dev: flaskhold x y z rx ry rz scale) the held bottle moved in the hand, to find where the palm cups it
		bool         g_holdSet = false;
		RE::NiPoint3 g_holdAt{}, g_holdRot{};
		float        g_holdScale = 1.0f;
		// (Noah, Dec 9: "I would also like to give the potions a visual effect based on their upgraded tier" - "A new layer each tier")
		// the bottle in your hand shows the layers up to its tier: t1_ the glow, t2_ the wisps, t3_ the pulse and sparks
		void FlaskHeldLook()
		{
			auto* p = RE::PlayerCharacter::GetSingleton();
			if (!p || !p->Is3DLoaded()) return;
			for (int k = 0; k < 2; ++k) {
				auto* root = p->Get3D(k == 1);
				if (!root) continue;
				for (const bool left : { false, true }) {
					const int el = FlaskHeld(left);
					if (el < 0 || el > 5) continue;
					auto* hand = root->GetObjectByName(left ? "SHIELD" : "WEAPON");
					auto* n = hand ? hand->GetObjectByName("AlchemistFlask") : nullptr;
					// (Dec 9, in game: the equipped model's root is renamed "Weapon  (<form id>)" when the game hangs it on the hand -
					// found by its own name it never was, so no tier layer was ever hidden and the Legendary particles never came)
					if (!n && hand && hand->AsNode()) for (auto& c : hand->AsNode()->GetChildren()) {
						if (c && c->AsNode() && std::string_view(c->name.c_str() ? c->name.c_str() : "").starts_with("Weapon")) { n = c.get(); break; }
					}
					if (!n) continue;
					// (Dec 9, in game: the inside's animation stood still in the hand - the game doesn't run a held model's own
					// controllers) each new bottle in the hand has its animations started
					{
						static RE::NiAVObject* started[2][2]{};
						if (started[k][left ? 1 : 0] != n) started[k][left ? 1 : 0] = n, RE::NiTimeController::StartAnimations(n);
					}
					const int t = std::clamp(Kit::FlaskTier(el), 0, 3);
					std::function<void(RE::NiAVObject*)> walk = [&](RE::NiAVObject* o) {
						if (!o) return;
						const std::string_view nm = o->name.c_str() ? o->name.c_str() : "";
						// (t<N>_ from that tier on; o<N>_ at that tier only - Noah, Dec 9: "Stronger difference", each tier's glow its own colour)
						// (o0_ at Base only - Dec 9, the bottles from his pictures: the picture is Legendary, Base its dimmest light)
						if (nm.size() > 3 && (nm[0] == 't' || nm[0] == 'o') && nm[2] == '_' && nm[1] >= (nm[0] == 'o' ? '0' : '1') && nm[1] <= '3') o->SetAppCulled(nm[0] == 't' ? t < nm[1] - '0' : t != nm[1] - '0');
						if (auto* nd = o->AsNode()) for (auto& c : nd->GetChildren()) walk(c.get());
					};
					walk(n);
					// (Dec 9: the Legendary particles hung on the bottle are gone - "Make the inside of the bottle have the cool animations",
					// "Nothing outside": each bottle's element moves inside its glass, tools/flaskinside.py) any left from the build before taken off
					if (auto* nn = n->AsNode()) {
						for (auto& c : nn->GetChildren()) if (c && std::string_view(c->name.c_str() ? c->name.c_str() : "").starts_with("FlaskAura")) { nn->DetachChild2(c.get()); break; }
					}
					if (g_holdSet) {
						n->local.translate = g_holdAt;
						n->local.rotate.SetEulerAnglesXYZ(g_holdRot.x * 0.017453f, g_holdRot.y * 0.017453f, g_holdRot.z * 0.017453f);
						n->local.scale = g_holdScale;
					}
				}
			}
		}
	}
	void DevFlaskHold(float a_x, float a_y, float a_z, float a_rx, float a_ry, float a_rz, float a_s)
	{
		g_holdSet = true, g_holdAt = { a_x, a_y, a_z }, g_holdRot = { a_rx, a_ry, a_rz }, g_holdScale = a_s;
		logger::info("dev: flaskhold {:.1f} {:.1f} {:.1f} / {:.0f} {:.0f} {:.0f} x{:.2f}", a_x, a_y, a_z, a_rx, a_ry, a_rz, a_s);
	}

	// (Noah, Dec 20: "I also want all of my mods debuffs to be audited and I think some weapons that aren't should give debuffs" - his
	// picks: the Javelin slows, the Carian Wand weakens, Riverstone and Voice of the Mountain slow, Soulrender drains, the Mace of the Bound
	// lays the Shadowflame, Whisper Edge bleeds, the Giant's Toe Club weakens, the Ward-Shield's bash paralyses; Sunbeam and Sun Touch burn,
	// Arcane Missiles weaken, Void Rift lays the Shadowflame, Gale Touch slows) each one the real thing, the same as the spells' own
	void LaySlow(RE::Actor* a_a, float a_secs) { Slow(a_a, a_secs); }
	void LayWeak(RE::Actor* a_a, float a_secs)
	{
		if (!a_a || a_a->IsDead()) return;
		auto& m = g_weakened[a_a->GetFormID()];
		m.until = std::max(m.until, g_alchClock + a_secs + Gun::DebuffExtra(Gun::kDebuffWeak));
		Gun::MarkDebuff(a_a, Gun::kDebuffWeak, a_secs);
	}
	void LayDrain(RE::Actor* a_a, float a_secs)
	{
		auto* p = RE::PlayerCharacter::GetSingleton();
		if (!a_a || a_a->IsDead() || !p) return;
		if (Gun::DebuffLeft(a_a->GetFormID(), Gun::kDebuffDrain) < 0.3f) Gun::Burn(a_a, WholeHealth() * 0.05f, a_secs, -1);   // (renewed near its end, never stacked)
		Gun::MarkDebuff(a_a, Gun::kDebuffDrain, a_secs);
		auto* av = p->AsActorValueOwner();
		av->RestoreActorValue(RE::ActorValue::kHealth, av->GetPermanentActorValue(RE::ActorValue::kHealth) * 0.01f);   // (1% of yours a hit)
	}
	void LayShadow(RE::Actor* a_a, int a_tier) { Shadowburn(a_a, a_tier); }
	void LayBleed(RE::Actor* a_a, float a_secs)
	{
		if (!a_a || a_a->IsDead()) return;
		if (Gun::DebuffLeft(a_a->GetFormID(), Gun::kDebuffBleed) < 0.3f) Gun::Burn(a_a, WholeHealth() * 0.07f, a_secs, -1);
		Gun::MarkDebuff(a_a, Gun::kDebuffBleed, a_secs);
	}
	void LayParalysis(RE::Actor* a_a, float a_secs)
	{
		if (!a_a || a_a->IsDead() || Director::IsBoss(a_a)) return;
		Gun::Hold(a_a, a_secs);
		Gun::MarkDebuff(a_a, Gun::kDebuffParalysis, a_secs);
	}
	void LayBurn(RE::Actor* a_a) { SetAlight(a_a, 0); }
	// (Dec 24, Plaguebearer) what the fallen carried laid on those near it: each the real debuff, no stronger than its own first touch
	void PassDebuffs(RE::Actor* a_from, std::uint32_t a_on, const RE::NiPoint3& a_at, float a_r)
	{
		int n = 0;
		for (auto* f : NearFoes(a_at, a_r, 8)) {
			if (!f || f == a_from || f->IsDead()) continue;
			auto has = [&](int k) { return (a_on >> k & 1u) && !(Gun::DebuffsOf(f->GetFormID()) >> k & 1u); };   // (what it has already is not laid twice)
			if (has(Gun::kDebuffAcid)) Acidburn(f, 0);
			if (has(Gun::kDebuffBleed)) LayBleed(f, 5.0f);
			if (has(Gun::kDebuffWeak)) LayWeak(f, 5.0f);
			if (has(Gun::kDebuffFire)) LayBurn(f);
			if (has(Gun::kDebuffFrost)) LaySlow(f, 5.0f);
			if (has(Gun::kDebuffDrain)) LayDrain(f, 3.0f);
			if (has(Gun::kDebuffShadow)) LayShadow(f, 0);
			if (has(Gun::kDebuffParalysis)) LayParalysis(f, 1.0f);
			++n;
		}
		if (static int said = 0; n && said++ < 10) logger::info("perk: Plaguebearer - {} passed its debuffs to {}", a_from ? a_from->GetName() : "?", n);
	}

	// (Dec 9: Deathbell Cloud) the weakened take 35% more; (Vampire Dust at Legendary) its ward takes a blow first
	float AlchTakenMult(RE::Actor* a_actor)
	{
		if (!a_actor) return 1.0f;
		auto it = g_weakened.find(a_actor->GetFormID());
		const float mark = Marked(a_actor) ? kMarkTaken : 1.0f;   // (Dec 13: the Necromancer's Death Mark)
		return (it != g_weakened.end() && it->second.until > g_alchClock ? kWeakTaken : 1.0f) * mark * PoisonCritMult(a_actor);   // (Dec 18: Weakness at Legendary, crits)
	}
	int SickleCoat() { return CoatNow(); }
	bool NecroFed() { return g_fedT > 0.0f; }   // (the Soul-fed Blade burning: src/Gun.cpp NecroLook)
	void NecroSouls(int a_n) { g_fedSouls = std::clamp(a_n, 0, kFedSouls - 1); g_souls = std::clamp(a_n * 2, 0, kSoulsPerCat - 1); logger::info("dev: {} souls toward the Soul-fed Blade, {} kills toward the Bonelord", g_fedSouls, g_souls); }   // (filming: dev necrosouls - n, and 2n for the greatblade)
	float AlchWard(float a_amount)
	{
		if (g_ward <= 0 || g_wardUntil < g_alchClock || a_amount <= 0) return a_amount;
		const float took = std::min(g_ward, a_amount);
		g_ward -= took;
		if (static int said = 0; said++ < 10) logger::info("alchemy: the ward took {:.1f} ({:.1f} left)", took, g_ward);
		return a_amount - took;
	}
	void TickAlchemy(float a_delta)
	{
		TickGoldClouds(a_delta);
		TickShadow(a_delta);
		TickSwords(a_delta);
		g_flaskCool = std::max(0.0f, g_flaskCool - a_delta), g_philCool = std::max(0.0f, g_philCool - a_delta);
		for (auto& c : g_flaskCools) c = std::max(0.0f, c - a_delta);
		TickNewFlasks(a_delta);
		TickAlchSpells(a_delta);
		TickDestSpells(a_delta);
		TickDoomcaller(a_delta);
		TickNecro(a_delta);
		FlaskHeldLook();
		TickGauntletBeam(a_delta);
		TickMutagen(a_delta);
		// (Noah, 2026-11-20: "whenever I sheath [a quarter staff] my hands are still in the holding the staff position but the staff is
		// invisible because it's on my back") a quarterstaff's put-away doesn't hand the pose back: a moment after it's away, the
		// body is let go to its plain stance
		{
			static bool  was = false;
			static float wait = -1.0f;
			static auto* qs = RE::TESDataHandler::GetSingleton()->LookupForm<RE::BGSKeyword>(0x0E4581, "NewArmoury.esp");
			if (auto* p = RE::PlayerCharacter::GetSingleton(); p && qs) {
				auto* w = p->GetEquippedObject(false);
				auto* weap = w ? w->As<RE::TESObjectWEAP>() : nullptr;
				const bool isQs = weap && weap->HasKeyword(qs);
				const bool drawn = p->AsActorState()->IsWeaponDrawn();
				if (was && !drawn && isQs) wait = 1.4f;
				was = drawn;
				if (wait > 0 && (wait -= a_delta) <= 0) {
					if (!drawn && isQs && !p->IsInKillMove() && !p->AsActorState()->IsSwimming()) {
						p->NotifyAnimationGraph("IdleForceDefaultState");
						logger::info("classes: the quarterstaff put away - your stance let go");
					}
				}
			}
		}
		TickClaws();
		TickHeldSeats();
		// (Noah: "when swinging the whips, I don't see the whip uncoil") its chain told again each time it's drawn - the
		// variable Animated Armoury's script sets on equipping doesn't outlive the weapon's 3D being put away and remade
		TickScytheSwap();
		TickSoulcaller(a_delta);
		auto* p = RE::PlayerCharacter::GetSingleton();
		if (!p || !p->Is3DLoaded() || p->IsDead() || ItemMenusOpen()) return;
		// (Noah: "turn off player voice grunts while casting the flasks") with a flask in hand your voice is quiet: its voice
		// type set aside while one is drawn, given back the moment none is
		if (auto* base = p->GetActorBase()) {
			static RE::BGSVoiceType* saved = nullptr;
			static bool               quiet = false;
			const bool flask = FlaskInHand(false) || FlaskInHand(true);
			// (a voice type of none falls back to the race's own - the grunts went on - so a voice with nothing to say instead)
			static auto* mute = RE::TESDataHandler::GetSingleton()->LookupForm<RE::BGSVoiceType>(gen::kSilentVoice, gen::kPlugin);
			if (flask && !quiet && mute) saved = base->voiceType, base->voiceType = mute, quiet = true;
			else if (!flask && quiet) base->voiceType = saved, quiet = false;
		}
		// (Noah: "when putting my flask away, the potion sitting on my waist is upside down") a flask hangs from its neck in the
		// hand (tools/flasks.py: the bottle down its -Y), and Skyrim's dagger sheath turns -Y up: on the hip it is turned over,
		// the cork up and the bottle down
		for (const bool left : { false, true }) {
			if (FlaskHeld(left) < 0 || Save::SinceWorldReady() < 6.0f) continue;  // (never while the save is still coming up)
			for (const bool first : { false, true }) {
				auto* root = p->Get3D(first);
				auto* sheath = root ? root->GetObjectByName(left ? "WeaponDaggerLeft" : "WeaponDagger") : nullptr;
				auto* node = sheath ? sheath->AsNode() : nullptr;
				if (!node) continue;
				for (auto& kid : node->GetChildren()) {
					if (!kid) continue;
					RE::NiMatrix3 flip;
					flip.entry[0][0] = -1.0f, flip.entry[1][1] = -1.0f, flip.entry[2][2] = 1.0f;  // (half a turn about its Z)
					flip.entry[0][1] = flip.entry[0][2] = flip.entry[1][0] = flip.entry[1][2] = flip.entry[2][0] = flip.entry[2][1] = 0.0f;
					if (kid->local.rotate.entry[0][0] > -0.99f || kid->local.rotate.entry[1][1] > -0.99f) kid->local.rotate = flip;  // (the body's own update carries it)
					kid->local.translate = {}, kid->local.scale = 1.0f;   // (the hand's placement - in the palm, Gun's PlaceHeldFlask - left behind)
				}
			}
		}
		static float look = 0;
		if ((look -= a_delta) > 0) return;
		look = 1.0f;
		for (int el = 0; el < 7; ++el) {  // an Alchemist's flasks never leave you (dropped or sold: back in the pack)
			auto* it = FlaskItem(el);
			// (Noah, Dec 9, 23:16: the six flasks removed for six hand spells) the six taken back; the Flask Lock Pistol (the wonder) stays
			if (el < 6) {
				if (it && p->GetItemCount(it) > 0) {
					if (auto* em = RE::ActorEquipManager::GetSingleton()) for (const bool left : { false, true }) if (p->GetEquippedObject(left) == it) em->UnequipObject(p, it, nullptr, 1, nullptr, false, true, false, true);
					p->RemoveItem(it, p->GetItemCount(it), RE::ITEM_REMOVE_REASON::kRemove, nullptr, nullptr);
					logger::info("alchemy: the flask {} taken back (the six spells in its place)", el);
				}
				if (auto* old = RE::TESDataHandler::GetSingleton()->LookupForm<RE::TESBoundObject>(gen::kFlaskPotion[el], gen::kPlugin); old && p->GetItemCount(old) > 0) p->RemoveItem(old, p->GetItemCount(old), RE::ITEM_REMOVE_REASON::kRemove, nullptr, nullptr);
				continue;
			}
			const bool owned = WonderState(coffer::kAlchemist) >= 4;
			if (it && owned && p->GetItemCount(it) <= 0) p->AddObjectToContainer(it, nullptr, 1, nullptr);
			// (the flasks were potions for a build: those taken back)
			if (auto* old = RE::TESDataHandler::GetSingleton()->LookupForm<RE::TESBoundObject>(gen::kFlaskPotion[el], gen::kPlugin); old && p->GetItemCount(old) > 0) p->RemoveItem(old, p->GetItemCount(old), RE::ITEM_REMOVE_REASON::kRemove, nullptr, nullptr);
		}
	}
	RE::TESObjectWEAP* Riftblade()
	{
		auto* f = RE::TESDataHandler::GetSingleton()->LookupForm(gen::kRiftblade, gen::kPlugin);
		return f ? f->As<RE::TESObjectWEAP>() : nullptr;
	}
	// (Noah: "the Spellsword should be a one-hand sword selected from one of the weapon mods to look unique") its blade
	RE::TESObjectWEAP* SpellswordBlade()
	{
		// (Noah: "use the Madness Sword for the Spellsword class's weapon") our copy of Saints & Seducers' Madness Sword; the
		// Bolgan Sword, then the Steel Spellsword, should its model be missing
		// (Noah: "the Valkyrie armour for a female Spellsword - it comes with a weapon, use it") a woman's blade is Odin's Wrath,
		// Awoken once her set reaches Tier III; a man's the Madness Sword
		// (Noah: "for the Spellsword class the female should have the madness sword as well") one blade for every Spellsword
		static constexpr std::pair<std::string_view, std::uint32_t> kBlade[] = { { gen::kPlugin, gen::kMadnessSword }, { "mihailhighfantasypack.esp", 0x065CAF }, { "Spellsword.esp", 0x00B550 } };
		for (const auto& [plugin, id] : kBlade) {
			if (auto* f = Lookup(id, plugin)) {
				if (auto* w = f->As<RE::TESObjectWEAP>()) return w;
			}
		}
		return nullptr;
	}
	int TwoHanderCount() { return static_cast<int>(std::size(kTwoHanders)); }
	RE::TESObjectWEAP* TwoHander(int a_i)
	{
		if (a_i < 0 || a_i >= TwoHanderCount()) return nullptr;
		auto* f = Lookup(kTwoHanders[a_i].id, kTwoHanders[a_i].plugin);
		return f ? f->As<RE::TESObjectWEAP>() : nullptr;
	}

	// ---- (Noah: the class armour sets - "each armour set its own way of gaining power, just like their weapons") ----
	// Summoner: the Arcane Conjurer Robes; Destruction: the Black Mage's robes, its look growing with the set's tiers;
	// Ranger: the Gondorian Ranger's; Spellsword: the Valkyrie's (a woman) or the DragonLord's robe armour and helmet
	// (a man). Every piece light armour weighing 1 (no slowing, no noise); the set's armour 10 at the start and 10 more for
	// each of its upgrades, shared out over its pieces (Kit::ArmourRating)
	namespace
	{
		struct Piece { const char* plugin; std::uint32_t id; };
		// (Noah, from the armour lookbook: "for Summoner use #9 without the gauntlets. for Destruction use #7 mage robes without
		// the gauntlets. for Alchemist use #33 without the gauntlets. for Spellsword use #6" - the gauntlets clipped the cloth;
		// "exactly as previewed": each set in its own mod's colours, the class colour only in the upgrade aura)
		// (Noah, 2026-11-21: the class sets "hyper realistic" on Skyrim's own armour, refitted to 3BA and HIMBO - no helmets but
		// hoods: Summoner the Necromancer robes, Destruction the Arch-Mage's, Alchemist the Morag Tong, Spellsword Ahzidal's) each
		// class's three pieces, ours (tools/armoursets.py); their look follows the tier (ApplySetLooks)
		std::vector<Piece> SetPieces(int a_cls, int, bool)
		{
			if (a_cls < 0 || a_cls > 3) return {};
			std::vector<Piece> out;
			for (const auto id : gen::kClassSet[a_cls]) out.push_back({ gen::kPlugin.data(), id });
			return out;
		}
		// (Noah: "the armor kits for all classes to stay the same visually through all the upgrades") every tier wears the
		// set's first look; an upgrade makes it glow as if enchanted (TickArmour)
		std::vector<RE::TESObjectARMO*> SetFormsAt(int a_cls, int a_look)
		{
			std::vector<RE::TESObjectARMO*> out;
			for (const auto& pc : SetPieces(a_cls, a_look, PlayerFemale())) {
				if (auto* f = Lookup(pc.id, pc.plugin)) if (auto* a = f->As<RE::TESObjectARMO>()) out.push_back(a);
			}
			return out;
		}
		std::vector<RE::TESObjectARMO*> SetForms(int a_cls, int)
		{
			std::vector<RE::TESObjectARMO*> out;
			for (const auto& pc : SetPieces(a_cls, 0, PlayerFemale())) {
				if (auto* f = Lookup(pc.id, pc.plugin)) if (auto* a = f->As<RE::TESObjectARMO>()) out.push_back(a);
			}
			return out;
		}
		// every piece of every tier the class's set has had (the Battle-mage's earlier looks)
		std::vector<RE::TESObjectARMO*> AllSetForms(int a_cls)
		{
			std::vector<RE::TESObjectARMO*> out;
			for (auto* a : SetFormsAt(a_cls, 0)) if (std::find(out.begin(), out.end(), a) == out.end()) out.push_back(a);  // (the earlier tiers' looks, taken back)
			for (int i = 0; i < 4; ++i) {   // (the class-coloured Black Mage robes every class wore before the lookbook's sets)
				if (auto* f = Lookup(gen::kClassArmour[a_cls][i], gen::kPlugin.data())) if (auto* a = f->As<RE::TESObjectARMO>(); a && std::find(out.begin(), out.end(), a) == out.end()) out.push_back(a);
			}
			return out;
		}
	}
	std::string ArmourSetName(int a_cls, int a_tier)
	{
		if (a_cls < 0 || a_cls > 3) return "Armor";
		static constexpr const char* kName[4] = { "Necromancer Set", "Battle-mage Set", "Alchemist Set", "Doomcaller Set" };   // (Noah: "renamed to their class like \"Alchemist Set\"")
		return a_tier >= 1 ? fmt::format("{} (Enchanted {})", kName[a_cls], a_tier >= 3 ? "III" : a_tier == 2 ? "II" : "I") : std::string(kName[a_cls]);
	}

	// (Noah: "the new armor sets also need to be renamed to their class like \"Alchemist Set\" or Destruction Set") each piece
	// named for its class's set and its place in it
	void NameSetPieces()
	{
		static constexpr const char* kSet[4] = { "Necromancer Set", "Battle-mage Set", "Alchemist Set", "Doomcaller Set" };
		using S = RE::BGSBipedObjectForm::BipedObjectSlot;
		for (int c = 0; c < 4; ++c) {
			for (auto* a : SetForms(c, 0)) {
				const char* part = (a->HasPartOf(S::kBody) || a->HasPartOf(static_cast<S>(1u << 28))) ? (c == 1 ? "Robes" : "Cuirass") : (a->HasPartOf(S::kHead) || a->HasPartOf(S::kHair)) ? "Hood" : a->HasPartOf(S::kHands) ? "Gauntlets" : a->HasPartOf(S::kFeet) ? (c == 3 ? "Sabatons" : "Boots") : "Piece";
				a->fullName = fmt::format("{} {}", kSet[c], part);
			}
		}
	}
	bool ArmourCarried(int a_cls, int a_tier)
	{
		auto* p = RE::PlayerCharacter::GetSingleton();
		if (!p) return false;
		for (auto* a : SetForms(a_cls, a_tier)) if (p->GetItemCount(a) > 0) return true;
		return false;
	}
	void GiveArmourSet(int a_cls, int a_tier, bool a_wear)
	{
		auto* p = RE::PlayerCharacter::GetSingleton();
		if (!p || ItemMenusOpen()) return;
		const auto want = SetForms(a_cls, a_tier);
		if (want.empty()) {
			logger::warn("classes: {}'s armour set not found (its mod missing?)", Name(a_cls));
			return;
		}
		// (the Battle-mage's set: the earlier look's pieces go as the new ones come)
		// (Noah: "I don't see the destruction class's full armor set in my inventory, I only see the destruction hood" - the
		// Alchemist's old look was the Destruction set's robes and boots, taken back when the test kit gave the Alchemist's
		// set after it) no class's current set is ever taken back
		std::vector<RE::TESObjectARMO*> keep;
		for (int k = 0; k < 4; ++k) for (auto* a : SetForms(k, 0)) keep.push_back(a);
		for (auto* a : AllSetForms(a_cls)) {
			if (std::find(want.begin(), want.end(), a) != want.end() || std::find(keep.begin(), keep.end(), a) != keep.end()) continue;
			if (const int n = p->GetItemCount(a); n > 0) p->RemoveItem(a, n, RE::ITEM_REMOVE_REASON::kRemove, nullptr, nullptr);
		}
		// (Dec 4, the play-test: from Destruction to the Spellsword, the Destruction hood stayed on over the Spellsword set) put on,
		// the other classes' pieces you still wear come off first
		if (a_wear) {
			if (auto* em = RE::ActorEquipManager::GetSingleton()) {
				for (int k = 0; k < 4; ++k) {
					if (k == a_cls) continue;
					for (auto* a : AllSetForms(k)) {
						if (a && std::find(want.begin(), want.end(), a) == want.end() && p->GetWornArmor(a->GetFormID()) == a) em->UnequipObject(p, a, nullptr, 1, nullptr, false, false, false, true);
					}
				}
			}
		}
		for (auto* a : want) GiveItem(p, a, p->GetItemCount(a) > 0 ? 0 : 1, a_wear);
		logger::info("classes: {} - {} (tier {}) given{}", Name(a_cls), ArmourSetName(a_cls, a_tier), a_tier, a_wear ? ", worn" : "");
	}
	// (Dec 22, 23:40, four launches: the game crashed or froze four seconds after his save came up) Precision keeps one list of weapon trails
	// for the whole game and adds to it from the game's animation threads with no lock: two of the dead beginning a swing in the same instant
	// break it - and a night here is full of them. Its listener is let in one thread at a time (never held longer than 20 ms, so it can't lock up)
	namespace PrecisionGuard
	{
		using Sink = RE::BSTEventSink<RE::BSAnimationGraphEvent>;
		using Src = RE::BSTEventSource<RE::BSAnimationGraphEvent>;
		using Fn = RE::BSEventNotifyControl (*)(Sink*, const RE::BSAnimationGraphEvent*, Src*);
		Fn                          g_was = nullptr;
		std::recursive_timed_mutex  g_one;
		RE::BSEventNotifyControl One(Sink* a_s, const RE::BSAnimationGraphEvent* a_e, Src* a_src)
		{
			std::unique_lock l(g_one, std::chrono::milliseconds(20));
			return g_was(a_s, a_e, a_src);
		}
		// its class's own table found by its name in the module (its type descriptor -> its locator -> the table), so any version of it is found
		void Install()
		{
			auto* mod = reinterpret_cast<const std::uint8_t*>(::GetModuleHandleW(L"Precision.dll"));
			if (!mod) return;
			const auto* nt = reinterpret_cast<const IMAGE_NT_HEADERS64*>(mod + reinterpret_cast<const IMAGE_DOS_HEADER*>(mod)->e_lfanew);
			auto over = [&](std::size_t a_step, std::size_t a_size, auto a_is) -> const std::uint8_t* {
				const auto* sec = IMAGE_FIRST_SECTION(nt);
				for (int i = 0; i < nt->FileHeader.NumberOfSections; ++i, ++sec) {
					if ((sec->Characteristics & IMAGE_SCN_MEM_EXECUTE) || !(sec->Characteristics & IMAGE_SCN_MEM_READ) || sec->Misc.VirtualSize < a_size) continue;
					const auto* b = mod + sec->VirtualAddress;
					for (std::size_t o = 0; o + a_size <= sec->Misc.VirtualSize; o += a_step) if (a_is(b + o)) return b + o;
				}
				return nullptr;
			};
			static constexpr char kName[] = ".?AVPrecisionHandler@@";
			const auto* name = over(8, sizeof(kName), [&](const std::uint8_t* p) { return std::memcmp(p, kName, sizeof(kName)) == 0; });
			if (!name) { logger::warn("precision: its handler not found - left as it is"); return; }
			const auto type = static_cast<std::uint32_t>(name - 0x10 - mod);
			const auto* col = over(4, 24, [&](const std::uint8_t* p) {
				const auto* d = reinterpret_cast<const std::uint32_t*>(p);
				return d[0] == 1 && d[1] == 0 && d[3] == type && d[5] == static_cast<std::uint32_t>(p - mod);
			});
			const auto* slot = col ? over(8, 24, [&](const std::uint8_t* p) { return *reinterpret_cast<const std::uint8_t* const*>(p) == col; }) : nullptr;
			if (!slot) { logger::warn("precision: its handler's table not found - left as it is"); return; }
			REL::Relocation<std::uintptr_t> vt{ reinterpret_cast<std::uintptr_t>(slot + 8) };
			g_was = reinterpret_cast<Fn>(*reinterpret_cast<const std::uintptr_t*>(slot + 16));
			vt.write_vfunc(0x1, reinterpret_cast<std::uintptr_t>(&One));
			logger::info("precision: its swings let in one thread at a time (table +{:X}, was +{:X})", static_cast<std::size_t>(slot + 8 - mod), reinterpret_cast<const std::uint8_t*>(g_was) - mod);
		}
	}
	// (once, as the game comes up) Precision's swings kept safe. The sets' capes and robes are src/ClothWear.cpp's (Dec 25: FSMP's meshes no longer worn)
	void PrecisionSafe()
	{
		static bool done = false;
		if (done) return;
		done = true;
		PrecisionGuard::Install();
		PrecisionHits::Install();
	}
	// (Noah: "the appearance of the armor sets needs to change each upgraded tier" - "Worn to legendary", the hood too) each
	// piece of the class's set wears its tier's look (Base worn, I its colour, II new trims, III glowing): its addon swapped
	// for the tier's; what you have on is put on again so the new look shows (Skyrim starts every load at the Base look)
	void ApplySetLooks(int a_cls, int a_tier)
	{
		auto* p = RE::PlayerCharacter::GetSingleton();
		auto* dh = RE::TESDataHandler::GetSingleton();
		if (!p || !dh || a_cls < 0 || a_cls > 3) return;
		const int t = std::clamp(a_tier, 0, 3);
		bool reset = false;
		for (int i = 0; i < 3; ++i) {
			auto* a = dh->LookupForm<RE::TESObjectARMO>(gen::kClassSet[a_cls][i], gen::kPlugin);
			auto* aa = dh->LookupForm<RE::TESObjectARMA>(gen::kClassSetLook[a_cls][i][t], gen::kPlugin);
			if (!a || !aa || a->armorAddons.empty() || a->armorAddons[0] == aa) continue;
			a->armorAddons[0] = aa;
			if (p->GetWornArmor(a->GetFormID()) == a) reset = true;
		}
		if (reset && p->Is3DLoaded()) {
			p->DoReset3D(false);
			logger::info("classes: {}'s set - tier {} look", Name(a_cls), t);
		}
	}
	// every second: the set's pieces as the rules want them (light, weight 1, the set's armour shared out), the Ranger's stride
	void TickArmour()
	{
		auto* p = RE::PlayerCharacter::GetSingleton();
		const int c = g_class.load();
		if (!p || c < 0) return;
		const int  rating = Kit::ArmourRating(c);
		const auto set = SetForms(c, std::max(0, Kit::ArmourTier(c)));
		ApplySetLooks(c, Kit::ArmourTier(c));
		static auto* lightKw = RE::TESForm::LookupByID<RE::BGSKeyword>(0x06BBD3);  // ArmorLight
		static auto* heavyKw = RE::TESForm::LookupByID<RE::BGSKeyword>(0x06BBD2);  // ArmorHeavy (no heavy armour's weight on you)
		for (int k = 0; k < 4; ++k) {
			for (auto* a : AllSetForms(k)) {
				if (!a) continue;
				a->bipedModelData.armorType = RE::BIPED_MODEL::ArmorType::kLightArmor;
				a->weight = 1.0f;
				if (lightKw && !a->HasKeyword(lightKw)) a->AddKeyword(lightKw);
				if (heavyKw && a->HasKeyword(heavyKw)) a->RemoveKeyword(heavyKw);
				// (Dec 23: only your own class's set showed any armour on its card - the other three read 0) each set by its own tier
				const auto kset = k == c ? set : SetForms(k, std::max(0, Kit::ArmourTier(k)));
				const int  krate = k == c ? rating : std::max(10, Kit::ArmourRating(k));
				const bool inSet = std::find(kset.begin(), kset.end(), a) != kset.end();
				const auto want = static_cast<std::uint32_t>(inSet && !kset.empty() ? std::lround(100.0 * krate / static_cast<double>(kset.size())) : 0);
				if (a->armorRating != want) a->armorRating = want;
			}
		}
		// (Noah: "the upgraded version to make the item look enchanted") the set's glow, its class's colour, from Tier I
		// (Noah: "give the player an aura when the armor is upgraded", faint to blazing) Tier I a sheen, Tier II wisps rising off you,
		// Tier III a full aura, each Ascend (three steps) brighter
		// (Noah: "The Aura needs to look like a super Saiyan around the player but not blinding thats fully animated 60 fps not a
		// pulse every 20 seconds" - "Flame Cloak", "Remove it, aura only") Skyrim's Flame Cloak hung on you for good, flames
		// licking up round your body in your class's colour: Tier I faint, each tier and Ascend a little brighter and bigger;
		// laid on again only if it went (a load, a death), painted once each time its model is made
		// (Noah, then: "the aura is too overwhelming, and I can't see anything in first person. I also need it to only be
		// visible when wearing the armor set that has the upgraded levels" - "Dawnguard Sun Aura") Auriel's sun aura glow
		// instead of the fire, only while the set's robe is on you and the set has been upgraded, hidden in first person
		{
			const int at = std::min(6, Kit::ArmourTier(c));
			bool worn = false;
			// (the Spellsword's cuirass is worn on slot 58, the body left bare under it)
			for (auto slot : { RE::BGSBipedObjectForm::BipedObjectSlot::kBody, static_cast<RE::BGSBipedObjectForm::BipedObjectSlot>(1u << 28) })
				if (auto* body = p->GetWornArmor(slot)) for (auto* a : SetForms(c, 0)) worn = worn || a == body;
			// (Noah, Nov 27 final - his picks, src above: AuraArt) which looks this class's set wears, the Legendary its second
			const bool legend = at >= 4;
			const bool on = worn && at >= 1 && p->Is3DLoaded() && !p->IsDead();
			// (Noah, Dec 5: "The armor aura is too overwhelming ... look like enchanted armor instead of a full aura" - "Skyrim enchant shimmer";
			// "the class armor effect also apply to the character model when it should only be on the armor itself") the Mantle, the Embers, the
			// Sheen round the whole body and the trail all taken off: Skyrim's enchant shimmer on each worn piece of the set, below
			(void)legend;
			const bool wantArt[2] = { false, false };
			const bool wantSheen = false;
			for (int i = 0; i < 2; ++i) {
				auto& A = g_auras[i];
				auto* art = RE::TESDataHandler::GetSingleton()->LookupForm<RE::BGSArtObject>(A.id, gen::kPlugin);
				RE::ModelReferenceEffect* mine = nullptr;
				if (art) if (auto* pl = RE::ProcessLists::GetSingleton()) pl->ForEachModelEffect([&](RE::ModelReferenceEffect* e) {
					if (e && e->artObject == art && e->target.get().get() == p && !e->finished) mine = e;
					return RE::BSContainer::ForEachResult::kContinue;
				});
				const bool want = art && wantArt[i];
				A.node = (mine && want) ? mine->artObject3D : nullptr;
				if (!want) {
					if (mine) mine->finished = true, mine->lifetime = 0.0f;
				} else if (!mine) {
					p->ApplyArtObject(art, -1.0f);
					A.wait = true, A.tier = at, A.cls = c;   // (painted the frame its model is in: TickFast)
				} else if (auto* o = mine->artObject3D.get(); o && (o != A.painted || A.paintedAt != at || A.paintedCls != c || A.paintedKey != AuraColour(c))) {
					if (o != A.painted) PaintAuraModel(i, o, c, at);   // (one TickFast missed)
					else mine->finished = true, mine->lifetime = 0.0f;  // (a new tier or colour: laid on again fresh)
					if (static int said = 0; said++ < 6) logger::info("classes: the armour's {} at tier {}", i == 0 ? "mantle" : "embers", at);
				}
			}
			// the Sheen: the rim of light in the class's colour (one shader at a time; another colour, the old one ended)
			{
				auto* dh = RE::TESDataHandler::GetSingleton();
				// (Dec 4 night, the test: "faint at Tier I, stronger each tier") Tier I and II wear a fainter sheen, Tier III and up the full one
				const auto& tierSheen = at <= 1 ? gen::kArmSheenT1 : at == 2 ? gen::kArmSheenT2 : gen::kArmSheen;
				auto* want = wantSheen && AuraColour(c) < 8 ? dh->LookupForm<RE::TESEffectShader>(tierSheen[AuraColour(c)], gen::kPlugin) : nullptr;
				bool have = false;
				if (auto* pl = RE::ProcessLists::GetSingleton()) pl->ForEachShaderEffect([&](RE::ShaderReferenceEffect* e) {
					if (!e || e->finished || e->target.get().get() != p || !e->effectData) return RE::BSContainer::ForEachResult::kContinue;
					for (const auto* arr : { &gen::kArmSheen, &gen::kArmSheenT1, &gen::kArmSheenT2 })
						for (auto id : *arr) {
							auto* sh = dh->LookupForm<RE::TESEffectShader>(id, gen::kPlugin);
							if (sh && e->effectData == sh) {
								if (sh == want) have = true;
								else e->finished = true, e->lifetime = 0.0f;
							}
						}
					return RE::BSContainer::ForEachResult::kContinue;
				});
				if (want && !have) p->ApplyEffectShader(want, -1.0f);
			}
			// (Dec 3, his ask: the auras "loosely attached, lagging smoothly behind you (a jump, a turn)") the aura's trail: motes shed
			// off you into the world that stay where they were born and drift up, so they stream behind as you move - with any class's
			// aura from Tier I, in third person only (in first person they would be born round the camera and cloud your view)
			{
				auto* dh = RE::TESDataHandler::GetSingleton();
				auto* cam = RE::PlayerCamera::GetSingleton();
				const bool third = cam && !cam->IsInFirstPerson();
				auto* want = static_cast<RE::TESEffectShader*>(nullptr);   // (Dec 5: no trail - the shimmer on the armour alone)
				(void)third;
				bool have = false;
				if (auto* pl = RE::ProcessLists::GetSingleton()) pl->ForEachShaderEffect([&](RE::ShaderReferenceEffect* e) {
					if (!e || e->finished || e->target.get().get() != p || !e->effectData) return RE::BSContainer::ForEachResult::kContinue;
					for (auto id : gen::kArmTrail) {
						auto* sh = dh->LookupForm<RE::TESEffectShader>(id, gen::kPlugin);
						if (sh && e->effectData == sh) {
							if (sh == want) have = true;
							else e->finished = true, e->lifetime = 0.0f;
						}
					}
					return RE::BSContainer::ForEachResult::kContinue;
				});
				if (want && !have) p->ApplyEffectShader(want, -1.0f);
			}
			// the enchant shimmer: Skyrim's own, in the class's colour (Tier I faint, II fuller, III and up full), laid on each worn piece's
			// own model - first and third person - and nothing else; laid again on a piece whose model was made anew
			{
				auto* dh = RE::TESDataHandler::GetSingleton();
				const int col = std::clamp(AuraColour(c), 0, 8);
				const int ti = std::clamp(at, 1, 3) - 1;
				// (Dec 22, seen in his game: over the Doomcaller's black leather it read as polished silver and drowned the runes - that set's own
				// light, his approved look, is all it wears)
				auto* want = on && c == 2 ? dh->LookupForm<RE::TESEffectShader>(gen::kArmShimmer[ti][col], gen::kPlugin) : nullptr;
				std::vector<RE::NiAVObject*> nodes;
				if (want) {
					const auto set = SetForms(c, 0);
					for (const bool fp : { false, true }) {
						const auto& b = p->GetBiped(fp);
						if (!b) continue;
						for (auto& o : b->objects) {
							auto* ar = o.item ? o.item->As<RE::TESObjectARMO>() : nullptr;
							auto* n = o.partClone.get();
							if (!ar || !n || std::find(set.begin(), set.end(), ar) == set.end()) continue;
							if (std::find(nodes.begin(), nodes.end(), n) == nodes.end()) nodes.push_back(n);
						}
					}
				}
				std::vector<RE::NiAVObject*> have;
				if (auto* pl = RE::ProcessLists::GetSingleton()) pl->ForEachShaderEffect([&](RE::ShaderReferenceEffect* e) {
					if (!e || e->finished || e->target.get().get() != p || !e->effectData) return RE::BSContainer::ForEachResult::kContinue;
					bool ours = false;
					for (const auto& row : gen::kArmShimmer) for (auto id : row) if (auto* sh = dh->LookupForm<RE::TESEffectShader>(id, gen::kPlugin); sh && sh == e->effectData) ours = true;
					if (!ours) return RE::BSContainer::ForEachResult::kContinue;
					auto* n = e->targetRoot.get();
					if (e->effectData == want && n && std::find(nodes.begin(), nodes.end(), n) != nodes.end() && std::find(have.begin(), have.end(), n) == have.end()) have.push_back(n);
					else e->finished = true, e->lifetime = 0.0f;
					return RE::BSContainer::ForEachResult::kContinue;
				});
				for (auto* n : nodes) {
					if (std::find(have.begin(), have.end(), n) != have.end()) continue;
					p->ApplyEffectShader(want, -1.0f, nullptr, false, false, n);
					if (static int said = 0; said++ < 8) logger::info("classes: the set's enchant shimmer on '{}' (tier {}, colour {})", n->name.c_str(), at, col);
				}
			}
		}
		// (the Gondorian set, Tier I) the Ranger's stride: 10% faster
		if (auto* swift = RE::TESDataHandler::GetSingleton()->LookupForm<RE::SpellItem>(gen::kSetSwift, gen::kPlugin)) {
			const bool want = false;  // (the Ranger's stride: gone with the Ranger)
			if (want != p->HasSpell(swift)) {
				if (want) p->AddSpell(swift); else p->RemoveSpell(swift);
				auto* av = p->AsActorValueOwner();  // (a speed change shows once the carry weight is touched)
				av->ModActorValue(RE::ACTOR_VALUE_MODIFIER::kTemporary, RE::ActorValue::kCarryWeight, 0.1f);
				av->ModActorValue(RE::ACTOR_VALUE_MODIFIER::kTemporary, RE::ActorValue::kCarryWeight, -0.1f);
			}
		}
	}
}

namespace coa::Classes
{
	bool ShoutMeter(const RE::TESForm* a_pw, float& a_left, float& a_most) { return ShoutMeterOf(a_pw, a_left, a_most); }
	bool DeathMarked(RE::Actor* a_a) { return Marked(a_a); }
}
