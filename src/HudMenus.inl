// (Noah, Nov 27 - Skyrim's menus, ours: "Inventory: remade", "Magic: remade", "Tab menu: remade", with his notes: "I want the
// inventory models as well for the items and the flasks would be in the weapons tab not its own. I also want the model cards like
// how it looks in my game right now") Skyrim's Inventory and Magic menus keep working as they do - the item's 3D model and its
// card (Untarnished UI's) stay; only their category bar and list are hidden, and ours drawn in their place, in Ember Tally:
// the categories as tabs along the top, the list cleaner (a rarity mark, the name, what it is, its count / value), the one
// selected lit. They read the menu's own lists every frame (the keys, the mouse wheel and the pad still drive Skyrim's), so the
// two can never disagree; a click on one of our rows selects it there, a second click uses it. If the menu's lists can't be
// found (another UI mod), nothing is hidden and nothing drawn - its paths are logged once.
// The Tab menu: four medallions round the middle (Skyrim's own buttons, hidden, still take the keys), the night and your
// essence over them, your class under them.
// (included in Hud.cpp's unnamed namespace, after HudTally.inl)

struct MenuLists
{
	std::string items, cats, holder;   // their paths in the movie ("" not found)
	bool searched = false, logged = false;
};
MenuLists g_invLists, g_magLists;

// a list in the movie: an object with an entry array and a selected index (SkyUI's and Skyrim's lists alike)
void FindLists(RE::GFxMovieView* mv, RE::GFxValue a_obj, const std::string& a_path, int a_depth, std::vector<std::pair<std::string, int>>& a_out)
{
	if (a_depth > 7 || !a_obj.IsObject()) return;
	RE::GFxValue entries, sel;
	if (a_obj.GetMember("entryList", &entries) && entries.IsArray() && a_obj.GetMember("selectedIndex", &sel) && sel.IsNumber()) {
		a_out.emplace_back(a_path, static_cast<int>(entries.GetArraySize()));
		return;
	}
	a_obj.VisitMembers([&](const char* a_name, const RE::GFxValue& a_v) {
		if (a_name && a_v.IsDisplayObject() && a_out.size() < 12) FindLists(mv, a_v, a_path + "." + a_name, a_depth + 1, a_out);
	});
}
bool ResolveLists(RE::GFxMovieView* mv, MenuLists& a_l, const char* a_menu)
{
	if (a_l.searched) return !a_l.items.empty();
	a_l.searched = true;
	// (SkyUI and the UIs built on it: _root.Menu_mc.inventoryLists.itemList / categoryList)
	for (const char* holder : { "_root.Menu_mc.inventoryLists", "_root.Menu_mc.InventoryLists_mc", "_root.InventoryLists_mc" }) {
		RE::GFxValue h, il, cl;
		if (!mv->GetVariable(&h, holder) || !h.IsObject()) continue;
		if (h.GetMember("itemList", &il) && il.IsObject()) a_l.items = std::string(holder) + ".itemList";
		else if (h.GetMember("ItemsList", &il) && il.IsObject()) a_l.items = std::string(holder) + ".ItemsList";
		if (h.GetMember("categoryList", &cl) && cl.IsObject()) a_l.cats = std::string(holder) + ".categoryList";
		else if (h.GetMember("CategoriesList", &cl) && cl.IsObject()) a_l.cats = std::string(holder) + ".CategoriesList";
		if (!a_l.items.empty()) { a_l.holder = holder; break; }
	}
	if (a_l.items.empty()) {   // (searched for)
		RE::GFxValue root;
		std::vector<std::pair<std::string, int>> found;
		if (mv->GetVariable(&root, "_root")) FindLists(mv, root, "_root", 0, found);
		for (const auto& [p, n] : found) logger::info("menus: {} - a list at {} ({} entries)", a_menu, p, n);
		std::string lower;
		for (const auto& [p, n] : found) {
			std::string q = p;
			std::transform(q.begin(), q.end(), q.begin(), [](unsigned char c) { return static_cast<char>(std::tolower(c)); });
			if (q.find("categor") != std::string::npos) a_l.cats = p;
			else if (a_l.items.empty() || q.find("item") != std::string::npos) a_l.items = p;
		}
		if (const auto dot = a_l.items.rfind('.'); dot != std::string::npos) a_l.holder = a_l.items.substr(0, dot);
	}
	logger::info("menus: {} - items {}, categories {}, holder {}", a_menu, a_l.items.empty() ? "not found" : a_l.items, a_l.cats.empty() ? "none" : a_l.cats, a_l.holder);
	return !a_l.items.empty();
}
struct MenuRow { std::string text, sub, right; int index = -1; bool equipped = false, selected = false; RE::FormID form = 0; float damage = -1, armor = -1, weight = -1, value = -1, cost = -1; int count = 1; };
// the entries the list shows now (its filter applied: SkyUI's listEnumeration, else every entry), and which is selected
std::vector<MenuRow> ReadList(RE::GFxMovieView* mv, const std::string& a_path, int& a_sel, bool a_cats)
{
	std::vector<MenuRow> out;
	a_sel = -1;
	RE::GFxValue list;
	if (!mv->GetVariable(&list, a_path.c_str()) || !list.IsObject()) return out;
	RE::GFxValue sel, entries, en, n;
	const int selIdx = list.GetMember("selectedIndex", &sel) && sel.IsNumber() ? static_cast<int>(sel.GetNumber()) : -1;
	auto readEntry = [&](const RE::GFxValue& e, int idx) {
		MenuRow r;
		RE::GFxValue t, c, eq, ii, fid, v, w, d, a, flag;
		if (e.GetMember("text", &t) && t.IsString()) r.text = t.GetString();
		const int count = e.GetMember("count", &c) && c.IsNumber() ? static_cast<int>(c.GetNumber()) : 1;
		if (e.GetMember("equipState", &eq) && eq.IsNumber()) r.equipped = eq.GetNumber() > 0.5;
		const bool own = e.GetMember("itemIndex", &ii) && ii.IsNumber();
		r.index = own ? static_cast<int>(ii.GetNumber()) : idx;
		if (e.GetMember("formId", &fid) && fid.IsNumber()) r.form = static_cast<RE::FormID>(fid.GetNumber());
		r.count = count;
		{
			RE::GFxValue x;
			if (e.GetMember("infoDamage", &x) && x.IsNumber()) r.damage = static_cast<float>(x.GetNumber());
			if (e.GetMember("infoArmor", &x) && x.IsNumber()) r.armor = static_cast<float>(x.GetNumber());
			if (e.GetMember("infoWeight", &x) && x.IsNumber()) r.weight = static_cast<float>(x.GetNumber());
			if (e.GetMember("infoValue", &x) && x.IsNumber()) r.value = static_cast<float>(x.GetNumber());
			if ((e.GetMember("infoSpellCost", &x) || e.GetMember("spellCost", &x) || e.GetMember("magickaCost", &x)) && x.IsNumber()) r.cost = static_cast<float>(x.GetNumber());
		}
		if (!a_cats) {
			if (count > 1) r.sub = fmt::format("x{}", count);
			if (e.GetMember("infoDamage", &d) && d.IsNumber() && d.GetNumber() > 0) r.right = fmt::format("{:.0f}", d.GetNumber());
			else if (e.GetMember("infoArmor", &a) && a.IsNumber() && a.GetNumber() > 0) r.right = fmt::format("{:.0f}", a.GetNumber());
			else if (e.GetMember("infoValue", &v) && v.IsNumber() && v.GetNumber() > 0) r.right = fmt::format("{:.0f}", v.GetNumber());
		}
		r.selected = own ? r.index == selIdx : idx == selIdx;   // (Dec 23: either number took the match - in the Magic menu another spell's debuffs and dots were shown)
		return r;
	};
	RE::GFxValue en2;
	if (list.GetMember("listEnumeration", &en2) && en2.IsObject() && en2.Invoke("size", &n) && n.IsNumber()) {
		const int sz = static_cast<int>(n.GetNumber());
		for (int i = 0; i < sz && i < 600; ++i) {
			RE::GFxValue e, arg(static_cast<double>(i));
			if (!en2.Invoke("at", &e, &arg, 1) || !e.IsObject()) continue;
			out.push_back(readEntry(e, i));
			if (out.back().selected) a_sel = static_cast<int>(out.size()) - 1;
		}
	} else if (list.GetMember("entryList", &entries) && entries.IsArray()) {
		for (std::uint32_t i = 0; i < entries.GetArraySize() && i < 600; ++i) {
			RE::GFxValue e;
			if (!entries.GetElement(i, &e) || !e.IsObject()) continue;
			RE::GFxValue filt;
			if (!a_cats && e.GetMember("filterFlag", &filt) && filt.IsNumber() && filt.GetNumber() == 0) continue;
			out.push_back(readEntry(e, static_cast<int>(i)));
			if (out.back().selected) a_sel = static_cast<int>(out.size()) - 1;
		}
	}
	return out;
}
// the selected entry set (a click on our row), and on a second click used
void ListSelect(RE::GFxMovieView* mv, const std::string& a_path, int a_index, bool a_press)
{
	RE::GFxValue list;
	if (!mv->GetVariable(&list, a_path.c_str()) || !list.IsObject()) return;
	if (a_press) {
		if (list.HasMember("onItemPress")) { RE::GFxValue arg(0.0); list.Invoke("onItemPress", nullptr, &arg, 1); }
		return;
	}
	if (list.HasMember("doSetSelectedIndex")) {
		std::array<RE::GFxValue, 2> args{ RE::GFxValue(static_cast<double>(a_index)), RE::GFxValue(1.0) };
		list.Invoke("doSetSelectedIndex", args);
	} else {
		list.SetMember("selectedIndex", RE::GFxValue(static_cast<double>(a_index)));
	}
}
// a Tablet or class weapon's rarity colour, from its form (0: none)
ImU32 RowRarity(RE::FormID a_form)
{
	if (!a_form) return 0;
	for (const auto& w : gen::kTabletWeapons) {
		if (auto* f = Forms::Ours(w.form); f && f->GetFormID() == a_form) {
			static constexpr ImU32 kRare[3] = { IM_COL32(61, 140, 255, 255), IM_COL32(168, 77, 255, 255), IM_COL32(255, 179, 41, 255) };
			return kRare[std::clamp(w.rarity, 0, 2)];
		}
	}
	return 0;
}
// (Noah, Nov 29: "the model needs to be centered and if the weapon has animations it should show the animations" - his answer: the
// look's effect moving on it as it turns) the item's own turning model: turned about its middle, not its grip (every child moved so
// the model's bound centres on the point it turns round), and a weapon of ours wearing its look, at the tier it's at
void InvModelTouch()
{
	// (Dec 20, his: "The inspect should be the normal Skyrim inspect for all my weapons in my mod") the model is left where and as big as
	// Skyrim puts it - no re-centring, no resizing, no moving its root - so Skyrim's own inspect turns it as it does any weapon; only the
	// look of the tier it's at is set on it
	auto* m = RE::Inventory3DManager::GetSingleton();
	if (!m) return;
	auto& lm = m->GetRuntimeData().loadedModels;
	static RE::NiAVObject* done = nullptr;
	if (lm.empty()) { done = nullptr; return; }
	auto* node = lm[0].spModel ? lm[0].spModel->AsNode() : nullptr;
	if (!node || node == done) return;
	done = node;
	auto* item = lm[0].itemBase;
	if (!item || !item->IsWeapon()) return;
	WeaponFx::ClassTierModel(node, item);
	if (const auto art = WeaponFx::ItemArt(item); !art.empty()) {
		if (auto look = Gun::LoadModel(std::string(art))) {
			node->AttachChild(look.get(), true);
			WeaponFx::CullForTier(look.get(), item);
		}
	}
	RE::NiUpdateData ud;
	node->Update(ud);
}
// (Noah, Dec 23, 19:14: "the 3D model above the card should be the perfect size so it's centered with the card") the turning model stood a little to the right of
// the card under it: moved this much, once each time a menu sets its place (dev invx <n>)
// (its place is read once, from Skyrim's interface settings, as an item menu opens - so the settings themselves are set over, as its size is)
float g_invDX = -11.5f;
void InvModelPlace()
{
	static constexpr const char* kX[2] = { "fInventory3DItemPosXWide:Interface", "fMagic3DItemPosXWide:Interface" };
	static float mine[2] = { 1e9f, 1e9f }, add[2] = {};
	auto* ini = RE::INISettingCollection::GetSingleton();
	if (!ini) return;
	bool moved = false;
	for (int i = 0; i < 2; ++i) {
		auto* st = ini->GetSetting(kX[i]);
		if (!st) { if (static bool told = false; !told) told = true, logger::warn("menus: no setting {}", kX[i]); continue; }
		const float now = st->GetFloat();
		if (std::abs(now - mine[i]) < 0.001f && add[i] == g_invDX) continue;
		const float base = std::abs(now - mine[i]) < 0.001f ? mine[i] - add[i] : now;
		add[i] = g_invDX, mine[i] = base + add[i], st->data.f = mine[i], moved = true;
		if (static int said = 0; said++ < 8) logger::info("menus: {} {:.1f} -> {:.1f}", kX[i], now, mine[i]);
	}
	if (auto* m = RE::Inventory3DManager::GetSingleton(); m && moved)
		logger::info("menus: the model's place now ({:.1f}, {:.1f}, {:.1f}) copy ({:.1f}, {:.1f}, {:.1f}), zoom {:.1f}", m->itemPos.x, m->itemPos.y, m->itemPos.z, m->itemPosCopy.x, m->itemPosCopy.y, m->itemPosCopy.z, m->GetRuntimeData().zoomDistance);
}
// (Dec 23, every card looked at: the Piston Lance, the Eclipse Edge, the Rimewick and the Riverstone showed the item before them) the chosen item's model
// asked for again when the menu still holds another's
void InvModelEnsure(RE::FormID a_form)
{
	static RE::FormID last = 0;
	static auto since = std::chrono::steady_clock::now();
	static int tries = 0;
	const auto now = std::chrono::steady_clock::now();
	if (a_form != last) { last = a_form, since = now, tries = 0; return; }
	auto* m = RE::Inventory3DManager::GetSingleton();
	auto* f = RE::TESForm::LookupByID(a_form);
	auto* b = f ? f->As<RE::TESBoundObject>() : nullptr;
	if (!m || !b || tries >= 2 || now - since < std::chrono::milliseconds(350 + 900 * tries)) return;
	auto& lm = m->GetRuntimeData().loadedModels;
	if (!lm.empty() && lm.back().itemBase == f && lm.back().spModel) { tries = 9; return; }
	++tries;
	logger::info("menus: {} is not the model shown ({} loaded, {} the last{}) - asked for again", f->GetName(), lm.size(), lm.empty() || !lm.back().itemBase ? "none" : lm.back().itemBase->GetName(),
		!lm.empty() && !lm.back().spModel ? ", empty" : "");
	if (tries == 2) { if (auto* w = f->As<RE::TESObjectWEAP>()) logger::info("menus: its model {}, first person {}", w->GetModel() ? w->GetModel() : "-", w->firstPersonModelObject && w->firstPersonModelObject->GetModel() ? w->firstPersonModelObject->GetModel() : "-"); }
	m->UnloadInventoryItem();
	m->LoadInventoryItem(b, nullptr);
}
// (Dec 16, his: "I also still don't see the tier indicators on the item cards for my weapons and armor or spells in my mod") an item of
// ours that has tiers: its tier (0 Base .. 3 Legendary), -1 none - a class weapon, the class's armour set, one of our spells
int TierOfItem(RE::TESForm* a_f)
{
	if (!a_f) return -1;
	if (a_f->IsWeapon()) return Kit::TierOfWeapon(a_f);
	if (a_f->Is(RE::FormType::Armor)) {
		for (int c = 0; c < 4; ++c)
			for (const auto id : gen::kClassArmour[c])
				if (auto* f = Forms::Ours(id); f && f == a_f) return Kit::ArmourTier(c);
		return -1;
	}
	if (a_f->Is(RE::FormType::Spell)) {
		const int i = Arcana::IndexOf(a_f);
		return i >= 0 ? std::clamp(Arcana::Ups(i), 0, 3) : -1;
	}
	return -1;
}
// (Noah, Dec 23, 19:14: "make sure all the items weapons spells and armor in my mod have descriptions in their inventory card") what Skyrim's card has no
// words for - our books, the Echo Shards, the dragon's harness - in a line or two of our own
std::string CardWords(RE::FormID a_form, const std::string& a_name)
{
	auto* f = a_form ? RE::TESForm::LookupByID(a_form) : nullptr;
	if (!f) return {};
	const std::string_view n = a_name.empty() ? std::string_view(f->GetName()) : std::string_view(a_name);
	auto has = [&](std::string_view k) { return n.find(k) != std::string_view::npos; };
	if (has("Dragon Harness")) return "Calls your dragon to you in the air. Jump from a height, then press Activate: it catches you and carries you. A closer bond makes it faster and stronger.";
	if (!f->Is(RE::FormType::Book)) return {};
	auto* file = f->GetFile(0);
	if (!file || !std::string_view(file->fileName).starts_with("CurseOfAlduin")) return {};
	if (has("Echo Shard:")) return "A splinter of Alduin's Echo that holds a memory of the curse. Read it to see and hear what it remembers. Twelve are hidden across Skyrim.";
	if (has("The Broken Words:")) return "The words carved on this city's Echo Altar, copied out. Read them for what the altar asks.";
	if (n == "The Curse of Alduin") return "Your book of the curse: the nights, the altars, the dead and every weapon in it, written as you find them.";
	if (has("Survivor's Guide")) return "How to live through the long night: read this first.";
	if (has("'s Path")) return "Your class's own book: its weapon, its spells and what each tier of them does.";
	return {};
}
// Dear Diary's own Inventory and Magic menus (his pick): their item card is theirs - the chosen item of ours with tiers gets three dots
// under its name on it (filled up to its tier), and the turning model is centred and tiered as in ours
void DiaryItemCard(RE::UI* a_ui, ImVec2 size)
{
	SKSE::GetTaskInterface()->AddUITask([] { InvModelTouch(); InvModelPlace(); });
	const bool magic = a_ui->IsMenuOpen(RE::MagicMenu::MENU_NAME) && !a_ui->IsMenuOpen(RE::InventoryMenu::MENU_NAME);
	const char* mname = magic ? RE::MagicMenu::MENU_NAME.data() : a_ui->IsMenuOpen(RE::InventoryMenu::MENU_NAME) ? RE::InventoryMenu::MENU_NAME.data() :
	                    a_ui->IsMenuOpen(RE::ContainerMenu::MENU_NAME) ? RE::ContainerMenu::MENU_NAME.data() : RE::BarterMenu::MENU_NAME.data();
	auto menu = a_ui->GetMenu(mname);
	auto* mv = menu ? menu->uiMovie.get() : nullptr;
	if (!mv) return;
	static MenuLists lists[4];
	auto& L = lists[magic ? 1 : std::string_view(mname) == RE::InventoryMenu::MENU_NAME ? 0 : std::string_view(mname) == RE::ContainerMenu::MENU_NAME ? 2 : 3];
	if (!ResolveLists(mv, L, mname)) return;
	int sel = -1;
	auto rows = ReadList(mv, L.items, sel, false);
	if (sel < 0 || sel >= static_cast<int>(rows.size()) || !rows[sel].form) return;
	if (!magic) SKSE::GetTaskInterface()->AddUITask([f = rows[sel].form] { InvModelEnsure(f); });
	const int tier = TierOfItem(RE::TESForm::LookupByID(rows[sel].form));
	const auto dbl = DebuffsOfItem(RE::TESForm::LookupByID(rows[sel].form));   // (Dec 18: the debuffs it lays, under its name)
	const std::string own = CardWords(rows[sel].form, rows[sel].text);
	if (tier < 0 && dbl.empty() && own.empty()) return;
	// where its name stands on the card: the card's name field's bounds, from the movie, put on the screen
	float cx = size.x * 0.7335f, cy = size.y * 0.698f;
	float cardTop = -1.0f;   // (Dec 20: the card's own top edge on the screen - the debuff rows stand above it)
	{
		static std::string found;
		static bool looked = false;
		RE::GFxValue root, fld;
		if (mv->GetVariable(&root, "_root")) {
			auto tryPath = [&](const std::string& p) { return mv->GetVariable(&fld, p.c_str()) && fld.IsDisplayObject(); };
			bool ok = !found.empty() && tryPath(found);
			if (!ok && !looked) {
				looked = true;
				for (const char* card : { "_root.Menu_mc.itemCard", "_root.Menu_mc.itemCardFadeHolder.ItemCard_mc", "_root.Menu_mc.ItemCardFadeHolder_mc.ItemCard_mc", "_root.ItemCard_mc", "_root.Menu_mc.ItemCard_mc" })
					for (const char* nm : { "ItemName", "ItemName_tf", "itemName", "ItemNameText", "SpellName" })
						if (!ok && tryPath(std::string(card) + "." + nm)) ok = true, found = std::string(card) + "." + nm;
				logger::info("menus: Dear Diary's item card name {}", ok ? found : std::string("not found - the dots stand at the card's usual place"));
			}
			RE::GFxValue b;
			if (ok && fld.Invoke("getBounds", &b, &root, 1) && b.IsObject()) {
				RE::GFxValue x0, x1, y1;
				b.GetMember("xMin", &x0), b.GetMember("xMax", &x1), b.GetMember("yMax", &y1);
				const auto r = mv->GetVisibleFrameRect();
				const float rw = r.right - r.left, rh = r.bottom - r.top;
				if (x0.IsNumber() && x1.IsNumber() && y1.IsNumber() && rw > 1 && rh > 1) {
					const float mid = static_cast<float>(x0.GetNumber() + x1.GetNumber()) * 0.5f;
					cx = (mid - r.left) / rw * size.x, cy = (static_cast<float>(y1.GetNumber()) - r.top) / rh * size.y + size.y * 0.008f;
				}
				// the card the name sits on: its top
				RE::GFxValue card, cb, cy0;
				if (const auto dot = found.rfind('.'); dot != std::string::npos && mv->GetVariable(&card, found.substr(0, dot).c_str()) && card.IsDisplayObject() &&
					card.Invoke("getBounds", &cb, &root, 1) && cb.IsObject() && (cb.GetMember("yMin", &cy0), cy0.IsNumber()) && rh > 1)
					cardTop = (static_cast<float>(cy0.GetNumber()) - r.top) / rh * size.y;
			}
		}
	}
	cx += size.x * 0.0262f;   // (Dec 23, seen in game: the name's field runs past its words - the card's own middle is this much to the right)
	auto* dl = ImGui::GetForegroundDrawList();
	const float u = TU(size), dr = 0.3f * u, gap = 1.05f * u;
	if (!dbl.empty()) {   // (under the dots, as wide as the card's middle)
		const float half = std::min(9.0f * u, size.x * 0.12f);
		// (Dec 20, seen in game: under the name they lay over the card's DAMAGE / WEIGHT line) above the card, clear of it
		const float rowsH = 1.75f * u * static_cast<float>(dbl.size() > 2 ? 1.6f : dbl.size()) + 0.4f * u;
		const float top = cardTop > 0.0f ? cardTop - rowsH - 0.3f * u : cy - 3.2f * u - rowsH;
		DrawDebuffRows(dl, dbl, cx - half, cx + half, top, u);
	}
	if (!own.empty()) {   // (where the card writes a weapon's words, in its own colour)
		const float px = 0.94f * u, lead = px * 1.45f, tw = size.x * 0.235f;
		float y = cy + size.y * 0.092f;
		std::string row;
		auto put = [&] { if (!row.empty()) TTextC(dl, HF(), px, cx, y, IM_COL32(222, 150, 92, 255), row, 0.02f), y += lead, row.clear(); };
		for (std::size_t p0 = 0, p1; p0 < own.size(); p0 = p1 + 1) {
			p1 = std::min(own.find(' ', p0), own.size());
			const std::string wd = own.substr(p0, p1 - p0);
			if (!row.empty() && Measure(HF(), px, row + " " + wd).x > tw) put();
			if (!wd.empty()) row += (row.empty() ? "" : " ") + wd;
		}
		put();
	}
	if (tier < 0) return;
	for (int i = 0; i < 3; ++i) {
		const ImVec2 c{ cx + (i - 1) * gap, cy };
		dl->AddCircleFilled(c, dr + 0.12f * u, IM_COL32(8, 5, 3, 200), 16);
		dl->AddCircle(c, dr, kTGold, 16, std::max(1.0f, 0.09f * u));
		if (i < tier) dl->AddCircleFilled(c, dr * 0.7f, kTGold, 16);
	}
}
void TallyItemMenu(RE::UI* a_ui, ImVec2 size, int a_clicks, bool a_magic)
{
	auto menu = a_ui->GetMenu(a_magic ? RE::MagicMenu::MENU_NAME : RE::InventoryMenu::MENU_NAME);
	auto* mv = menu ? menu->uiMovie.get() : nullptr;
	if (mv && !a_magic && false) {   // (Nov 28: Edge UI out - the Inventory remade as his pick: our list, our card, the game's 3D model)
		// (Noah's later pick, Nov 27: the Inventory "recoloured" - Untarnished UI's layout as he has it, in the Curse's colours)
		// the whole page warmed: its whites to our parchment, its greys to ember-browns (its 3D model is the game's, not the page's)
		RE::GFxValue root;
		if (mv->GetVariable(&root, "_root") && root.IsDisplayObject()) {
			RE::GRenderer::Cxform cx;
			cx.matrix[RE::GRenderer::Cxform::kR][RE::GRenderer::Cxform::kMult] = 1.0f, cx.matrix[RE::GRenderer::Cxform::kR][RE::GRenderer::Cxform::kAdd] = 0.0f;
			cx.matrix[RE::GRenderer::Cxform::kG][RE::GRenderer::Cxform::kMult] = 0.88f, cx.matrix[RE::GRenderer::Cxform::kG][RE::GRenderer::Cxform::kAdd] = 0.0f;
			cx.matrix[RE::GRenderer::Cxform::kB][RE::GRenderer::Cxform::kMult] = 0.70f, cx.matrix[RE::GRenderer::Cxform::kB][RE::GRenderer::Cxform::kAdd] = 0.0f;
			cx.matrix[RE::GRenderer::Cxform::kA][RE::GRenderer::Cxform::kMult] = 1.0f, cx.matrix[RE::GRenderer::Cxform::kA][RE::GRenderer::Cxform::kAdd] = 0.0f;
			root.SetCxform(cx);
		}
		return;
	}
	SKSE::GetTaskInterface()->AddUITask([] { InvModelTouch(); });   // (the item's model: centred, wearing its look)
	auto& L = a_magic ? g_magLists : g_invLists;
	if (!mv) return;
	if (!ResolveLists(mv, L, a_magic ? "Magic" : "Inventory")) {
		if (!mv->GetVisible()) mv->SetVisible(true);   // (its lists not found: Skyrim's own menu shown rather than nothing)
		return;
	}
	// (Noah, Nov 29: "make the model much larger so it almost fills that bottom right space on the card. this should apply to all of
	// skyrims and my mods items" - and the magic's the same) the game turns every item's and spell's own 3D model: its size is
	// Skyrim's interface settings, which SkyUI sets again as a menu opens - ours are set over them every frame the menu is up, the
	// size it had times 1.7 (a size Skyrim keeps for this session only, never written to your Skyrim.ini)
	{
		static float base[2] = { -1.0f, -1.0f };
		static constexpr const char* kScale[2] = { "fInventory3DItemPosScaleWide:Interface", "fMagic3DItemPosScaleWide:Interface" };
		if (auto* ini = RE::INISettingCollection::GetSingleton()) {
			if (auto* st = ini->GetSetting(kScale[a_magic ? 1 : 0])) {
				float& b0 = base[a_magic ? 1 : 0];
				if (b0 < 0.0f || std::abs(st->GetFloat() - b0 * 1.7f) > 0.001f) b0 = st->GetFloat();   // (SkyUI set it again: that's the base)
				st->data.f = b0 * 1.7f;
			}
		}
	}
	int sel = -1, csel = -1;
	auto rows = ReadList(mv, L.items, sel, false);
	auto cats = L.cats.empty() ? std::vector<MenuRow>{} : ReadList(mv, L.cats, csel, true);
	// Skyrim's own bar and list out of sight (they still take the keys); ours over where they were - and (Nov 28) its item card and
	// bottom bar too: ours stand at the right, under the item's own 3D model
	if (!L.holder.empty()) mv->SetVariable((L.holder + "._alpha").c_str(), RE::GFxValue(0.0));
	for (const char* v : { "_root.Menu_mc.itemCard._alpha", "_root.Menu_mc.bottomBar._alpha", "_root.Menu_mc.itemCardFadeHolder._alpha", "_root.Menu_mc.ItemCardFadeHolder_mc._alpha", "_root.Menu_mc.BottomBar_mc._alpha" }) {
		mv->SetVariable(v, RE::GFxValue(0.0));
	}
	// (Dec 2, his clips: "flickers Skyrim UI before ours") the menu was hidden whole as it opened (Hud::HideOnOpen): shown again
	// only now its own list, card and bar are out of sight
	if (!mv->GetVisible()) mv->SetVisible(true);
	auto* dl = ImGui::GetForegroundDrawList();
	const float u = TU(size);
	const ImVec2 A{ size.x * 0.03f, size.y * 0.1f };
	const float W = std::min(size.x * 0.36f, 30.0f * u);
	// (a smoke behind it, fading to the right)
	dl->AddRectFilledMultiColor({ 0, 0 }, { A.x + W + 6 * u, size.y }, IM_COL32(8, 5, 3, 200), IM_COL32(8, 5, 3, 0), IM_COL32(8, 5, 3, 0), IM_COL32(8, 5, 3, 200));
	TText(dl, HF(), 0.7f * u, { A.x, A.y - 2.6f * u }, kTLab, a_magic ? "MAGIC" : "INVENTORY", 0.45f);
	// the categories as tabs (Skyrim's own, in its order: the flasks are weapons, so they stand under Weapons)
	float tx = A.x, ty = A.y - 1.4f * u;
	for (int i = 0; i < static_cast<int>(cats.size()); ++i) {
		const auto& c = cats[i];
		if (c.text.empty()) continue;
		std::string nm = Upper(c.text);
		const float tw = TMeasure(HF(), 0.78f * u, nm, 0.2f).x;
		if (tx + tw > A.x + W + 4 * u) { tx = A.x, ty += 1.5f * u; }
		const bool on = i == csel;
		TText(dl, HF(), 0.78f * u, { tx, ty }, on ? kTInk : kTTxt, nm, 0.2f);
		if (on) dl->AddRectFilled({ tx, ty + 1.15f * u }, { tx + tw, ty + 1.3f * u }, kTAcc);
		tx += tw + 1.4f * u;
	}
	const float listTop = ty + 2.2f * u;
	dl->AddRectFilled({ A.x, listTop - 0.6f * u }, { A.x + W, listTop - 0.54f * u }, IM_COL32(232, 112, 63, 89));
	// the rows: the selected one kept in view
	const float rh = 2.1f * u;
	const int vis = std::max(4, static_cast<int>((size.y * 0.9f - listTop) / rh));
	static int first = 0;
	if (sel >= 0) {
		if (sel < first) first = sel;
		if (sel >= first + vis) first = sel - vis + 1;
	}
	first = std::clamp(first, 0, std::max(0, static_cast<int>(rows.size()) - vis));
	const ImVec2 m = Cursor(size);
	static int lastClickRow = -1;
	for (int i = first; i < static_cast<int>(rows.size()) && i < first + vis; ++i) {
		const auto& r = rows[i];
		const float y = listTop + (i - first) * rh;
		const bool on = i == sel;
		const bool hover = m.x >= A.x && m.x <= A.x + W && m.y >= y && m.y < y + rh - 0.2f * u;
		if (on) {
			dl->AddRectFilledMultiColor({ A.x, y }, { A.x + W, y + rh - 0.2f * u }, IM_COL32(255, 122, 60, 82), IM_COL32(0, 0, 0, 0), IM_COL32(0, 0, 0, 0), IM_COL32(255, 122, 60, 82));
			dl->AddRectFilled({ A.x, y }, { A.x + 0.22f * u, y + rh - 0.2f * u }, kTAcc);
		} else if (hover) {
			dl->AddRectFilled({ A.x, y }, { A.x + W, y + rh - 0.2f * u }, IM_COL32(255, 255, 255, 14));
		}
		const ImU32 rc = RowRarity(r.form);
		if (rc) dl->AddQuadFilled({ A.x + 1.0f * u, y + rh * 0.5f - 0.35f * u }, { A.x + 1.35f * u, y + rh * 0.5f }, { A.x + 1.0f * u, y + rh * 0.5f + 0.35f * u }, { A.x + 0.65f * u, y + rh * 0.5f }, rc);
		if (r.equipped) dl->AddCircleFilled({ A.x + 1.0f * u, y + rh * 0.5f }, 0.2f * u, kTGold, 10);
		std::string nm = r.text;
		const float maxW = W - 6.0f * u;
		while (nm.size() > 4 && Measure(HF(), 1.0f * u, nm).x > maxW) nm = nm.substr(0, nm.size() - 4) + "...";
		TText(dl, HF(), 1.0f * u, { A.x + 2.0f * u, y + 0.35f * u }, on ? kTInk : kTTxt, nm, 0.02f);
		if (!r.sub.empty()) TText(dl, Inter(), 0.62f * u, { A.x + 2.0f * u + Measure(HF(), 1.0f * u, nm).x + 0.6f * u, y + 0.65f * u }, kTTxt, r.sub);
		if (!r.right.empty()) TTextR(dl, HF(), 0.9f * u, A.x + W - 0.8f * u, y + 0.45f * u, on ? kTGold : Fade(kTGold, 0.8f), r.right);
		if (hover && a_clicks > 0) {   // (a click selects it; a click on the one selected uses it)
			ListSelect(mv, L.items, r.index, on && lastClickRow == i);
			lastClickRow = i;
		}
	}
	if (rows.size() > static_cast<std::size_t>(vis)) {   // (how far down)
		const float track = vis * rh, f = static_cast<float>(first) / std::max(1, static_cast<int>(rows.size()) - vis);
		const float bh = std::max(2.0f * u, track * vis / rows.size());
		dl->AddRectFilled({ A.x + W + 0.5f * u, listTop + (track - bh) * f }, { A.x + W + 0.7f * u, listTop + (track - bh) * f + bh }, IM_COL32(232, 112, 63, 150));
	}
	if (rows.empty()) TText(dl, Inter(), 0.8f * u, { A.x + 1.0f * u, listTop }, kTTxt, "Nothing here");
	// (Noah, Nov 28: the Inventory remade, "the item models on the right side too ... a nice space under the weapon information on
	// the right box") the chosen one's card at the right, under where the game turns its 3D model
	if (sel >= 0 && sel < static_cast<int>(rows.size())) {
		const auto& r = rows[sel];
		const float px0 = size.x * 0.64f, px1 = size.x * 0.95f, py1 = size.y * 0.9f;
		std::vector<std::pair<std::string, std::string>> facts;
		if (r.damage > 0) facts.emplace_back("DAMAGE", fmt::format("{:.0f}", r.damage));
		if (r.armor > 0) facts.emplace_back("ARMOR", fmt::format("{:.0f}", r.armor));
		if (r.cost > 0) facts.emplace_back("MAGICKA", fmt::format("{:.0f}", r.cost));
		if (r.weight >= 0 && !a_magic) facts.emplace_back("WEIGHT", fmt::format("{:.1f}", r.weight));
		if (r.value >= 0 && !a_magic) facts.emplace_back("VALUE", fmt::format("{:.0f}", r.value));
		if (r.count > 1) facts.emplace_back("CARRIED", fmt::format("{}", r.count));
		const float ph = 6.6f * u;
		const float py0 = py1 - ph;
		dl->AddRectFilledMultiColor({ px0, py0 }, { px1, py1 }, IM_COL32(12, 7, 4, 0), IM_COL32(12, 7, 4, 190), IM_COL32(12, 7, 4, 190), IM_COL32(12, 7, 4, 0));
		// (Dec 18, his: each debuff it lays - his emblem, its name, what it does and how long - above the card)
		if (const auto dbl = DebuffsOfItem(r.form ? RE::TESForm::LookupByID(r.form) : nullptr); !dbl.empty()) {
			const float hh = 1.75f * u * static_cast<float>(dbl.size()) + 0.4f * u;
			DrawDebuffRows(dl, dbl, px0, px1, py0 - hh - 0.3f * u, u);
		}
		dl->AddRectFilled({ px0 + 2.0f * u, py0 }, { px1, py0 + 0.06f * u }, IM_COL32(232, 112, 63, 110));
		const ImU32 rc = RowRarity(r.form);
		std::string nm = Upper(r.text);
		while (nm.size() > 4 && TMeasure(HFB(), 1.5f * u, nm, 0.1f).x > px1 - px0 - 3.0f * u) nm = nm.substr(0, nm.size() - 4) + "...";
		TTextR(dl, HFB(), 1.5f * u, px1 - 1.0f * u, py0 + 0.8f * u, rc ? rc : kTInk, nm, 0.1f);
		// (Dec 16, his test: "put the tier dots on the inventory card as well" - his pick: under the weapon name) a class weapon's tier:
		// three dots under its name, filled up to its tier (Base none, Legendary all three)
		float eqRight = px1 - 1.0f * u;
		if (const int tier = !a_magic && r.form ? Kit::TierOfWeapon(RE::TESForm::LookupByID(r.form)) : -1; tier >= 0) {
			const float dr = 0.28f * u, gap = 0.95f * u, cy = py0 + 2.85f * u;
			for (int i = 0; i < 3; ++i) {
				const ImVec2 c{ px1 - 1.0f * u - dr - (2 - i) * gap, cy };
				dl->AddCircle(c, dr, Fade(kTGold, 0.9f), 14, std::max(1.0f, 0.08f * u));
				if (i < tier) dl->AddCircleFilled(c, dr * 0.72f, kTGold, 14);
			}
			eqRight = px1 - 1.0f * u - 2 * gap - 2 * dr - 0.9f * u;
		}
		if (r.equipped) TTextR(dl, HF(), 0.62f * u, eqRight, py0 + 2.55f * u, kTGold, "EQUIPPED", 0.35f);
		const float cw = std::min(7.0f * u, (px1 - px0 - 2.0f * u) / std::max<std::size_t>(1, facts.size()));
		float fx = px1 - 1.0f * u - cw * static_cast<float>(facts.size());
		for (const auto& [k, v] : facts) {
			TTextC(dl, HFB(), 1.3f * u, fx + cw * 0.5f, py0 + 3.4f * u, kTInk, v);
			TTextC(dl, HF(), 0.55f * u, fx + cw * 0.5f, py0 + 5.0f * u, kTLab, k, 0.3f);
			fx += cw;
		}
	}
	// (the bottom bar's place: what you carry, against what you can)
	if (!a_magic) {
		if (auto* pl = RE::PlayerCharacter::GetSingleton()) {
			auto* av = pl->AsActorValueOwner();
			const float w = av->GetActorValue(RE::ActorValue::kInventoryWeight), cap = av->GetActorValue(RE::ActorValue::kCarryWeight);
			TText(dl, HF(), 0.7f * u, { A.x, size.y * 0.94f }, w > cap ? IM_COL32(230, 110, 90, 255) : kTLab, fmt::format("CARRYING {:.0f} / {:.0f}", w, cap), 0.3f);
		}
	}
	if (!L.logged) {
		L.logged = true;
		logger::info("menus: {} drawn ours - {} rows, {} categories", a_magic ? "Magic" : "Inventory", rows.size(), cats.size());
	}
}
// the Tab menu: Skyrim's own hidden, and ours whole - four medallions round the middle, the night and essence over them, your class
// under them. (Noah, Nov 28: "when I hit circle, I can't go into my magic menu, items, or skills, or the map. But when I hit circle
// and then I click X, it brings up the Edges UI inventory") the ring takes its own keys now: the stick, the d-pad, W A S D or the
// arrows point at one, the mouse lights the one under it; A / Cross, Enter, E or a click opens it; B / Circle, Tab, Esc or a right
// click closes the ring. Skyrim's own Tab menu never sees a key while ours is up (MenuControlsGate).
std::atomic<bool> g_tweenOwn{ false };   // ours is up (the gate keeps Skyrim's Tab menu's keys from it)
// the Tab menu up on its own (not under a menu it opened)
bool TweenOurs(RE::UI* a_ui)
{
	return a_ui && a_ui->IsMenuOpen(RE::TweenMenu::MENU_NAME) && !a_ui->IsMenuOpen(RE::MainMenu::MENU_NAME) && !a_ui->IsMenuOpen(RE::InventoryMenu::MENU_NAME) &&
	       !a_ui->IsMenuOpen(RE::MagicMenu::MENU_NAME) && !a_ui->IsMenuOpen(RE::MapMenu::MENU_NAME) && !a_ui->IsMenuOpen(RE::StatsMenu::MENU_NAME);
}
void TweenOpen(int a_which)
{
	static constexpr const char* kName[4] = { "SKILLS", "MAGIC", "ITEMS", "MAP" };
	logger::info("menus: the ring - {}", kName[std::clamp(a_which, 0, 3)]);
	Tasks::AddUI([a_which] {
		auto* q = RE::UIMessageQueue::GetSingleton();
		if (!q) return;
		q->AddMessage(RE::TweenMenu::MENU_NAME, RE::UI_MESSAGE_TYPE::kHide, nullptr);
		const RE::BSFixedString menu = a_which == 0 ? RE::StatsMenu::MENU_NAME : a_which == 1 ? RE::MagicMenu::MENU_NAME : a_which == 2 ? RE::InventoryMenu::MENU_NAME : RE::MapMenu::MENU_NAME;
		q->AddMessage(menu, RE::UI_MESSAGE_TYPE::kShow, nullptr);
	});
}
void TallyTween(RE::UI* a_ui, ImVec2 size, const Hud::State& s, float now, int a_clicks)
{
	auto menu = a_ui->GetMenu(RE::TweenMenu::MENU_NAME);
	auto* mv = menu ? menu->uiMovie.get() : nullptr;
	if (!mv) return;
	mv->SetVisible(false);
	g_tweenOwn = true;
	auto* dl = ImGui::GetForegroundDrawList();
	const float u = TU(size);
	const ImVec2 c{ size.x * 0.5f, size.y * 0.5f };
	dl->AddRectFilled({ 0, 0 }, size, IM_COL32(6, 5, 4, 110));
	const float R = 9.0f * u, mr = 3.2f * u;
	struct Med { const char* name; ImVec2 at; int icon; };
	const Med meds[4] = { { "SKILLS", { c.x, c.y - R }, 0 }, { "MAGIC", { c.x - R * 1.35f, c.y }, 1 }, { "ITEMS", { c.x + R * 1.35f, c.y }, 2 }, { "MAP", { c.x, c.y + R }, 3 } };
	// the keys: a direction points at its medallion; accept opens it; back closes the ring
	static int sel = -1;
	static double lastSeen = -10.0;
	if (ImGui::GetTime() - lastSeen > 0.3) sel = -1, Audio::Ui(gen::Sound::sx_ui_tab_open, 0.8f);   // (newly opened: none chosen until you point; his Sounds tab's open)
	lastSeen = ImGui::GetTime();
	static int heard = -1;   // (his Sounds tab: moving between the four signs)
	TmIn in{ g_padMove.exchange(0), g_padAccept.exchange(0), g_padBack.exchange(0), g_padSide.exchange(0), g_wheel.exchange(0), g_padTab.exchange(0), g_padDel.exchange(0) };
	{
		float lx = g_lsX.load(), ly = g_lsY.load();   // (the stick, held: where it points)
		if (float px, py; InputSwitch::PadLeftStick(px, py)) lx = px, ly = py;
		if (std::hypot(lx, ly) > 0.5f) sel = std::abs(ly) >= std::abs(lx) ? (ly > 0 ? 0 : 3) : (lx < 0 ? 1 : 2);
	}
	if (in.moves < 0) sel = 0;
	else if (in.moves > 0) sel = 3;
	if (in.sides < 0) sel = 1;
	else if (in.sides > 0) sel = 2;
	const ImVec2 m = Cursor(size);
	static TmMouse mouse;
	mouse.Note(m, in);
	for (int i = 0; i < 4; ++i) if (mouse.on && std::hypot(m.x - meds[i].at.x, m.y - meds[i].at.y) < mr * 1.25f) sel = i;
	if (sel != heard) { if (sel >= 0 && heard >= 0) Audio::Ui(gen::Sound::sx_ui_tab_switch, 0.7f); heard = sel; }
	if (in.backs > 0) {
		Audio::Ui(gen::Sound::sx_ui_tab_close, 0.8f);   // (his Sounds tab: the Tab ring closes)
		Tasks::AddUI([] { if (auto* q = RE::UIMessageQueue::GetSingleton()) q->AddMessage(RE::TweenMenu::MENU_NAME, RE::UI_MESSAGE_TYPE::kHide, nullptr); });
	} else if ((in.accepts > 0 && sel >= 0) || (a_clicks > 0 && sel >= 0 && std::hypot(m.x - meds[sel].at.x, m.y - meds[sel].at.y) < mr * 1.25f)) {
		TweenOpen(sel);
	}
	static double tabLast = -1.0;   // (the signs' clocks: the time since the last frame drawn, none after a gap)
	const double tabDt = tabLast < 0 || ImGui::GetTime() - tabLast > 0.25 ? 0.0 : ImGui::GetTime() - tabLast;
	tabLast = ImGui::GetTime();
	for (const auto& md : meds) {
		const bool hover = md.icon == sel;
		const float br = hover ? 1.0f : 0.75f + 0.1f * std::sin(now * 1.5f + md.icon);
		for (int g = 3; g >= 1; --g) dl->AddCircleFilled(md.at, mr + g * 0.25f * u, IM_COL32(255, 122, 60, static_cast<int>(20 * br)), 40);
		dl->AddCircleFilled(md.at, mr, IM_COL32(18, 11, 7, 235), 40);
		dl->AddCircle(md.at, mr, Fade(hover ? kTAcc : kTGold, br), 40, 0.16f * u);
		dl->AddCircle(md.at, mr - 0.45f * u, Fade(kTEmb, 0.5f * br), 40, 0.06f * u);
		const float r = 1.0f * u;
		const ImU32 ic = Fade(hover ? kTAcc : kTInk, br);
		// (Noah, Nov 29: "make the icons for each category animated that makes sense for the menu like the magic tab should have a
		// magical high quality animation") each medallion's sign alive: the skills' bars rising in turn, an arcane circle turning
		// round a living flame with sparks orbiting it, the pack swaying with a coin flashing out of it, the map's route drawing
		// itself to its mark under a swinging needle
		const ImVec2 o = md.at;
		const float sp = hover ? 1.6f : 1.0f;
		// (Noah, Nov 30: "the animations for the icons should be very high quality with 4k effects and 60fps so it's smooth and has
		// a clean loop of the animation") each sign drawn ahead (tools/tabicons.py): 120 frames a 2 s loop at 60 fps, 256 px each,
		// shown frame by frame - its own clock sped up while you point at it; the signs below stay as the stand-in if a sheet is missing
		{
			// (Dec 2: these paths were written with single back-slashes - "\\T", "\\u", "\\t" read as escapes - so every sheet was "missing" and
			// the plain stand-ins drawn instead; forward slashes now)
			static constexpr const wchar_t* kSheet[4] = { L"Data/Textures/CurseOfAlduin/ui/tabicon_skills.dds", L"Data/Textures/CurseOfAlduin/ui/tabicon_magic.dds",
				L"Data/Textures/CurseOfAlduin/ui/tabicon_items.dds", L"Data/Textures/CurseOfAlduin/ui/tabicon_map.dds" };
			static ID3D11ShaderResourceView* sheet[4]{};
			static bool tried = false;
			static double clock[4]{};
			if (!tried && g_device) {
				tried = true;
				for (int i = 0; i < 4; ++i) {
					if (FAILED(DirectX::CreateDDSTextureFromFile(g_device, kSheet[i], nullptr, &sheet[i]))) sheet[i] = nullptr;
					logger::info("hud: Tab sign {} {}", i, sheet[i] ? "loaded" : "missing - drawn plain");
				}
			}
			if (auto* tex = sheet[md.icon]) {
				clock[md.icon] = std::fmod(clock[md.icon] + tabDt * sp, 2.0);
				const int f = static_cast<int>(clock[md.icon] * 60.0) % 120, fc = f % 12, fr = f / 12;
				// (Noah, Nov 30: "make sure the icons are centered with the gold background circles") each sign's frame centred on its
				// medallion's centre - every sign is drawn round the middle of its frame
				const float h = 2.0f * u * (md.icon == 1 ? 1.25f : 1.15f);
				const ImVec2 uv0{ fc / 12.0f, fr / 10.0f }, uv1{ (fc + 1) / 12.0f, (fr + 1) / 10.0f };
				const int lit = static_cast<int>(255 * std::clamp(br, 0.0f, 1.0f));
				dl->AddImage(ImTextureID(reinterpret_cast<std::uintptr_t>(tex)), { o.x - h, o.y - h }, { o.x + h, o.y + h }, uv0, uv1, IM_COL32(lit, lit, lit, 255));
				TTextC(dl, HFB(), 0.9f * u, md.at.x, md.at.y + mr + 0.5f * u, Fade(hover ? kTInk : kTTxt, br), md.name, 0.3f);
				continue;
			}
		}
		switch (md.icon) {
		case 0: {   // skills: three bars rising in turn, each topped with a spark as it peaks
			for (int q = 0; q < 3; ++q) {
				const float ph = std::fmod(now * 0.9f * sp + q * 0.33f, 1.0f), hgt = (0.45f + 0.35f * (q + 1) / 3.0f + 0.25f * std::sin(ph * 6.2832f)) * r * 1.4f;
				const float x = o.x - r + q * r;
				dl->AddLine({ x, o.y + r * 0.8f }, { x, o.y + r * 0.8f - hgt }, ic, 0.24f * u);
				dl->AddCircleFilled({ x, o.y + r * 0.8f - hgt - 0.18f * u }, 0.1f * u * (0.6f + 0.4f * std::sin(ph * 6.2832f)), Fade(kTAcc, br), 8);
			}
			break;
		}
		case 1: {   // magic: two rune rings turning against each other round a living flame, sparks orbiting
			const float t = now * sp;
			const ImU32 arc = IM_COL32(150, 190, 255, static_cast<int>(220 * br)), arc2 = IM_COL32(190, 150, 255, static_cast<int>(200 * br));
			dl->AddCircle(o, r * 1.25f, Fade(arc, 0.55f), 40, 0.06f * u);
			for (int q = 0; q < 8; ++q) {   // the outer ring's runes
				const float an = t * 0.6f + q * 0.7854f;
				const ImVec2 rp{ o.x + std::cos(an) * r * 1.25f, o.y + std::sin(an) * r * 1.25f };
				dl->AddLine({ rp.x - std::sin(an) * 0.14f * u, rp.y + std::cos(an) * 0.14f * u }, { rp.x + std::cos(an) * 0.18f * u, rp.y + std::sin(an) * 0.18f * u }, arc, 0.07f * u);
			}
			ImVec2 tri[2][3];   // the inner star, turning the other way
			for (int k = 0; k < 2; ++k)
				for (int v = 0; v < 3; ++v) { const float an = -t * 0.9f + k * 3.1416f + v * 2.0944f - 1.5708f; tri[k][v] = { o.x + std::cos(an) * r * 0.95f, o.y + std::sin(an) * r * 0.95f }; }
			dl->AddPolyline(tri[0], 3, Fade(arc2, 0.7f), ImDrawFlags_Closed, 0.06f * u);
			dl->AddPolyline(tri[1], 3, Fade(arc2, 0.7f), ImDrawFlags_Closed, 0.06f * u);
			// the flame: three tongues flickering, white at the heart
			for (int k = 0; k < 3; ++k) {
				const float fl = 0.85f + 0.2f * std::sin(t * (7.0f + k * 2.3f) + k), w = r * (0.55f - k * 0.13f), hgt = r * (1.15f - k * 0.25f) * fl;
				const ImU32 col = k == 0 ? Fade(IM_COL32(120, 150, 255, 255), br) : k == 1 ? Fade(IM_COL32(190, 170, 255, 255), br) : Fade(IM_COL32(245, 240, 255, 255), br);
				const float sway = std::sin(t * 3.1f + k) * 0.12f * r;
				const ImVec2 fp[7] = { { o.x - w, o.y + r * 0.5f }, { o.x - w * 0.9f, o.y }, { o.x - w * 0.35f + sway * 0.5f, o.y - hgt * 0.5f }, { o.x + sway, o.y - hgt * 0.9f },
					{ o.x + w * 0.35f + sway * 0.5f, o.y - hgt * 0.5f }, { o.x + w * 0.9f, o.y }, { o.x + w, o.y + r * 0.5f } };
				dl->AddConvexPolyFilled(fp, 7, (col & 0x00FFFFFF) | (static_cast<ImU32>(k == 2 ? 230 : 150) << 24));
			}
			for (int q = 0; q < 5; ++q) {   // sparks orbiting, each fading as it turns
				const float an = t * (1.2f + q * 0.17f) + q * 1.2566f, rr = r * (1.4f + 0.12f * std::sin(t * 2.0f + q));
				dl->AddCircleFilled({ o.x + std::cos(an) * rr, o.y + std::sin(an) * rr * 0.9f }, 0.08f * u, IM_COL32(220, 230, 255, static_cast<int>(255 * br * (0.4f + 0.6f * (0.5f + 0.5f * std::sin(an * 2.0f))))), 8);
			}
			break;
		}
		case 2: {   // items: the pack swaying, a coin flashing up out of it now and then
			const float sw = std::sin(now * 1.8f * sp) * 0.1f;
			const auto rot = [&](float x, float y) { return ImVec2{ o.x + x * std::cos(sw) - y * std::sin(sw), o.y + x * std::sin(sw) + y * std::cos(sw) }; };
			const ImVec2 p[4] = { rot(-r * 0.8f, -r * 0.3f), rot(r * 0.8f, -r * 0.3f), rot(r * 0.6f, r * 0.9f), rot(-r * 0.6f, r * 0.9f) };
			dl->AddPolyline(p, 4, ic, ImDrawFlags_Closed, 0.16f * u);
			const ImVec2 hc = rot(0, -r * 0.3f);
			dl->PathArcTo(hc, r * 0.45f, 3.1416f + sw, 6.2832f + sw, 12);
			dl->PathStroke(ic, 0, 0.16f * u);
			const float ph = std::fmod(now * 0.6f * sp, 1.0f);
			if (ph < 0.45f) {
				const float q = ph / 0.45f, cy = o.y - r * 0.3f - std::sin(q * 3.1416f) * r * 1.1f;
				dl->AddCircleFilled({ o.x + r * 0.2f, cy }, 0.2f * u, Fade(IM_COL32(255, 205, 90, 255), br * (1.0f - q * 0.3f)), 12);
				dl->AddLine({ o.x + r * 0.2f - 0.08f * u, cy - 0.06f * u }, { o.x + r * 0.2f + 0.04f * u, cy - 0.12f * u }, IM_COL32(255, 255, 230, static_cast<int>(220 * br)), 0.05f * u);
			}
			break;
		}
		default: {   // map: the folded map, a route drawing itself to its mark, the needle swinging
			const ImVec2 p[8] = { { o.x - r, o.y - r * 0.6f }, { o.x - r * 0.33f, o.y - r * 0.9f }, { o.x + r * 0.33f, o.y - r * 0.6f }, { o.x + r, o.y - r * 0.9f }, { o.x + r, o.y + r * 0.6f }, { o.x + r * 0.33f, o.y + r * 0.9f }, { o.x - r * 0.33f, o.y + r * 0.6f }, { o.x - r, o.y + r * 0.9f } };
			dl->AddPolyline(p, 8, ic, ImDrawFlags_Closed, 0.16f * u);
			const float ph = std::fmod(now * 0.45f * sp, 1.0f);
			const int n = static_cast<int>(ph * 10);
			for (int q = 0; q < n; ++q) {   // the route, dot by dot
				const float t2 = q / 9.0f;
				dl->AddCircleFilled({ o.x - r * 0.7f + t2 * r * 1.3f, o.y + r * 0.45f - std::sin(t2 * 3.1416f) * r * 0.7f }, 0.06f * u, Fade(kTAcc, br), 6);
			}
			if (ph > 0.9f) dl->AddText(nullptr, 0.8f * u, { o.x + r * 0.5f, o.y + r * 0.2f }, Fade(kTAcc, br), "x");
			const float nd = std::sin(now * 2.2f * sp) * 0.6f;   // the needle
			dl->AddLine({ o.x - std::sin(nd) * r * 0.5f, o.y + std::cos(nd) * r * 0.5f }, { o.x + std::sin(nd) * r * 0.5f, o.y - std::cos(nd) * r * 0.5f }, Fade(IM_COL32(230, 90, 60, 255), br), 0.1f * u);
			break;
		}
		}
		TTextC(dl, HFB(), 0.9f * u, md.at.x, md.at.y + mr + 0.5f * u, Fade(hover ? kTInk : kTTxt, br), md.name, 0.3f);
	}
	// (Noah, Nov 28: "Instead of the night counter and cursed essence balance at the top make it display my players level and current
	// class") your class and level over them, the level's progress under it
	{
		const int cls = Classes::Get();
		auto* p = RE::PlayerCharacter::GetSingleton();
		const int lvl = p ? p->GetLevel() : 0;
		const std::string top = cls >= 0 ? Upper(std::string(Classes::Name(cls))) : std::string("THE CURSE OF ALDUIN");
		TTextC(dl, HFB(), 2.0f * u, c.x, c.y - R - mr - 5.2f * u, kTInk, top, 0.2f, IM_COL32(232, 90, 40, 255), 0.3f * u);
		const float fy = c.y - R - mr - 3.0f * u;
		TTextC(dl, HF(), 0.95f * u, c.x, fy, kTLab, fmt::format("LEVEL {}", lvl), 0.3f);
		float xp = 0.0f;
		if (p) if (auto* sk = p->GetInfoRuntimeData().skills; sk && sk->data && sk->data->levelThreshold > 0) xp = std::clamp(sk->data->xp / sk->data->levelThreshold, 0.0f, 1.0f);
		TBar(dl, { c.x - 6.0f * u, fy + 1.3f * u }, 12.0f * u, 0.16f * u, xp, kTAcc, IM_COL32(255, 255, 255, 40), true);
	}
}

// ---- (Noah, Nov 28: "I also still see Edge's UI's quests, general stats, and system settings when I click start" - his pick: "Build
// ours now") the Esc journal, ours: QUESTS, STATS and SYSTEM along the top (LB / RB, Q / E, or a click), Skyrim's own journal hidden
// under it and never sent a key (MenuControlsGate). SYSTEM holds Resume, Save, Load, Settings, Mod Configuration (Skyrim's journal shown
// again for SkyUI's pages), Co-op Party and Quit. QUESTS lists what is under way with its goals; a quest chosen and accepted goes on
// (or off) the compass. STATS: you, the Curse and your records.
std::atomic<bool> g_journalRaw{ false };   // (Mod Configuration) Skyrim's journal under SkyUI's settings page, its keys its own, until that page closes
std::atomic<bool> g_rawFresh{ false };     // (Mod Configuration just pressed: its steps start again)
std::atomic<int>  g_startTab{ -1 };        // -1: chosen as the journal opens (Esc: SYSTEM; the journal key: QUESTS)
std::atomic<bool> g_startViaEsc{ true };
bool StartOwn(RE::UI* a_ui)
{
	return Hud::kTally && a_ui && a_ui->IsMenuOpen(RE::JournalMenu::MENU_NAME) && !a_ui->IsMenuOpen(RE::MainMenu::MENU_NAME) && !g_journalRaw;
}
void CloseJournal()
{
	Tasks::AddUI([] { if (auto* q = RE::UIMessageQueue::GetSingleton()) q->AddMessage(RE::JournalMenu::MENU_NAME, RE::UI_MESSAGE_TYPE::kHide, nullptr); });
}
// returns false while it isn't ours (Mod Configuration's raw journal)
bool TallyStart(RE::UI* a_ui, ImVec2 size, const Hud::State& s, int a_clicks, float dt)
{
	auto jm = a_ui->GetMenu(RE::JournalMenu::MENU_NAME);
	auto* mv = jm ? jm->uiMovie.get() : nullptr;
	if (g_journalRaw) {
		// (Noah, Dec 2: Mod Configuration handed him Skyrim's whole journal - "sometimes the Skyrim UI takes over" - his pick: straight
		// to our settings, back returns to our menu) the journal's own pages stay hidden; its System page's MOD CONFIGURATION is chosen
		// for you (SkyUI's settings live there), so all you see is SkyUI's settings page with ours on it. When that page closes, our
		// journal is back. If the settings page never comes up, Skyrim's journal is shown as before rather than nothing at all
		static int    step = 0;
		static double t0 = 0;
		const double  now = ImGui::GetTime();
		if (g_rawFresh.exchange(false)) step = 0, t0 = now;
		if (!mv) return false;
		mv->SetVisible(true);
		RE::GFxValue vis, alpha, fvis;
		const bool panelUp = mv->GetVariable(&vis, "_root.ConfigPanelFader.configPanel._visible") && vis.IsBool() && vis.GetBool() &&
		                     mv->GetVariable(&alpha, "_root.ConfigPanelFader._alpha") && alpha.IsNumber() && alpha.GetNumber() > 1.0 &&
		                     !(mv->GetVariable(&fvis, "_root.ConfigPanelFader._visible") && fvis.IsBool() && !fvis.GetBool());
		if (step < 9) mv->SetVariable("_root.QuestJournalFader._visible", RE::GFxValue(false));
		if (step == 0) {
			RE::GFxValue menu, list, entries;
			if (mv->GetVariable(&menu, "_root.QuestJournalFader.Menu_mc") && menu.IsObject() && menu.HasMember("SwitchPageToFront")) {
				RE::GFxValue args[2] = { RE::GFxValue(2), RE::GFxValue(true) };   // (the System page)
				menu.Invoke("SwitchPageToFront", nullptr, args, 2);
			}
			int idx = -1;
			if (mv->GetVariable(&list, "_root.QuestJournalFader.Menu_mc.SystemFader.Page_mc.CategoryList") && list.IsObject() && list.GetMember("entryList", &entries) && entries.IsArray()) {
				for (std::uint32_t i = 0; i < entries.GetArraySize(); ++i) {
					RE::GFxValue e, t;
					if (!entries.GetElement(i, &e) || !e.IsObject() || !e.GetMember("text", &t) || !t.IsString()) continue;
					std::string up = t.GetString();
					std::transform(up.begin(), up.end(), up.begin(), [](unsigned char c) { return static_cast<char>(std::toupper(c)); });
					if (up.find("MOD") != std::string::npos && up.find("CONFIG") != std::string::npos) { idx = static_cast<int>(i); break; }
				}
			}
			if (idx >= 0) {
				if (list.HasMember("doSetSelectedIndex")) {
					RE::GFxValue args[2] = { RE::GFxValue(idx), RE::GFxValue(0) };
					list.Invoke("doSetSelectedIndex", nullptr, args, 2);
				} else {
					list.SetMember("selectedIndex", RE::GFxValue(idx));
				}
				// (Dec 4, the play-test under Dear Diary's journal: the Enter sent here opened nothing - a blurred world and the cursor,
				// SkyUI's settings never shown) the journal's own call that opens them, when it has one; the Enter otherwise
				RE::GFxValue menu2;
				const bool direct = mv->GetVariable(&menu2, "_root.QuestJournalFader.Menu_mc") && menu2.IsObject() && menu2.Invoke("ConfigPanelOpen", nullptr, nullptr, 0);
				if (!direct) DevTools::PressKey(RE::INPUT_DEVICE::kKeyboard, 0x1C, 0.05f);   // (Enter: the entry taken, as if you had)
				logger::info("journal: Mod Configuration - SkyUI's settings asked for (entry {}, {})", idx, direct ? "its own call" : "Enter");
				step = 1, t0 = now;
			} else if (now - t0 > 0.6) {
				logger::info("journal: Mod Configuration - the entry wasn't found: Skyrim's journal shown instead");
				step = 9;
			}
		} else if (step == 1) {
			if (static double said = -1; now - said > 0.5) {   // (Dec 4) what the settings page's holder says, while waiting for it
				said = now;
				logger::info("journal: Mod Configuration - waiting: panel visible {} fader alpha {:.0f} fader visible {}", vis.IsBool() ? (vis.GetBool() ? "yes" : "no") : "?",
					alpha.IsNumber() ? alpha.GetNumber() : -1.0, fvis.IsBool() ? (fvis.GetBool() ? "yes" : "no") : "?");
			}
			if (panelUp && now - t0 > 0.35) step = 2;
			else if (now - t0 > 2.0) logger::info("journal: Mod Configuration - SkyUI's page didn't come up: Skyrim's journal shown instead"), step = 9;
		} else if (step == 2) {
			// (Dec 4, the play-test: Esc in SkyUI's page went back to the journal's own System page - which we keep hidden - and the
			// fader's values above never changed, so it sat as a blurred world and a cursor until a second Esc) what the page's
			// clips say, written out whenever it changes, and the panel's own fade taken as closed too
			auto num = [&](const char* a_path) { RE::GFxValue v; return mv->GetVariable(&v, a_path) && v.IsNumber() ? v.GetNumber() : -1.0; };
			auto flag = [&](const char* a_path) { RE::GFxValue v; return mv->GetVariable(&v, a_path) && v.IsBool() ? (v.GetBool() ? 1 : 0) : -1; };
			const double pa = num("_root.ConfigPanelFader.configPanel._alpha"), ff = num("_root.ConfigPanelFader._currentframe"), qf = num("_root.QuestJournalFader._currentframe"),
			             qa = num("_root.QuestJournalFader._alpha"), mf = num("_root.QuestJournalFader.Menu_mc._currentframe");
			const int pv = flag("_root.ConfigPanelFader.configPanel._visible");
			const std::string sig = fmt::format("panel alpha {:.0f} visible {} | its fader frame {:.0f} | journal fader frame {:.0f} alpha {:.0f} | journal frame {:.0f}", pa, pv, ff, qf, qa, mf);
			static std::string lastSig;
			static double sigT = 0;
			if (sig != lastSig) lastSig = sig, sigT = now, logger::info("journal: Mod Configuration - {}", sig);
			static double ff0 = -2;
			if (now - t0 < 1.0) ff0 = ff;   // (its fader's frame once it has come up)
			const bool faded = (pa >= 0 && pa <= 1.0) || pv == 0 || (now - t0 > 1.0 && ff0 >= 0 && ff >= 0 && ff != ff0 && now - sigT > 0.4);
			if (panelUp && !faded) return false;
			logger::info("journal: Mod Configuration closed - ours again");
			mv->SetVariable("_root.QuestJournalFader._visible", RE::GFxValue(true));
			g_journalRaw = false, step = 0;
			return false;
		}
		if (step == 9) mv->SetVariable("_root.QuestJournalFader._visible", RE::GFxValue(true));
		return false;
	}
	if (mv) mv->SetVisible(false);
	auto* dl = ImGui::GetForegroundDrawList();
	const float u = TU(size), W = size.x, H = size.y;
	static double lastSeen = -10.0;
	static float openA = 0.0f;
	static int page = 0;       // 0 the tabs, 1 Load
	static int focus = 0, ask = 0, askFocus = 0;   // ask: the QUIT question open (its answers: the main menu, the desktop)
	static std::vector<Compass::JournalQuest> quests;
	static int qsel = 0;
	static float qscroll = 0;
	const bool fresh = ImGui::GetTime() - lastSeen > 0.3;
	lastSeen = ImGui::GetTime();
	if (fresh) {
		openA = 0.0f, page = 0, focus = 0, ask = 0, qsel = 0, qscroll = 0;
		if (g_startTab.load() < 0) g_startTab = g_startViaEsc ? 2 : 0;
		// (Noah, Nov 28: "The quests tab needs to look as good as the edges UI look make sure it works for my mod as well as base Skyrim
		// quests and lore") the Curse's own first, Skyrim's by kind (the DLCs' and every other mod's quests among them), the lore's
		// pages, then what's done
		quests.clear();
		{
			int freed = 0;
			for (int t = 0; t < static_cast<int>(gen::kTowns.size()); ++t) freed += Curse::Freed(t) ? 1 : 0;
			Compass::JournalQuest c;
			c.title = "The Curse of Alduin", c.kind = s.round > 0 ? fmt::format("Night {}  \xC2\xB7  {} of {} cities freed", s.round, freed, gen::kTowns.size()) : fmt::format("{} of {} cities freed", freed, gen::kTowns.size());
			c.section = "THE CURSE OF ALDUIN", c.ours = true, c.active = true;
			// (Dec 4, the polish pass: "Survive the night: wave 23" by day, after night 23 was survived - its number called a wave, and
			// the night already won) the night under way, or by day the one that falls next
			// (Noah, Dec 14: "remove [Survive Night 2 - it falls at dusk] ... this is where player would see only the main objectives like
			// the free every city's echo altar from the curse") only the Curse's main objectives
			c.goals.emplace_back(fmt::format("Free every city's Echo Altar from the curse ({} of {})", freed, gen::kTowns.size()), freed >= static_cast<int>(gen::kTowns.size()));
			quests.push_back(std::move(c));
			std::string st, goal;
			float frac = 0, timer = 0;
			if (Eggs::Strip(st, goal, frac, timer) && !st.empty()) {
				Compass::JournalQuest e;
				e.title = st, e.kind = "A whisper of the Echo Altar", e.section = "THE CURSE OF ALDUIN", e.ours = true, e.active = true;
				if (!goal.empty()) e.goals.emplace_back(goal, false);
				quests.push_back(std::move(e));
			}
			if (const std::string line = Eggs::Line(); !line.empty()) {
				Compass::JournalQuest e;
				e.title = Classes::Get() >= 0 ? std::string(Classes::Name(Classes::Get())) + "'s Path" : std::string("Your Path");
				e.kind = "Your class's quest", e.section = "THE CURSE OF ALDUIN", e.ours = true;
				e.goals.emplace_back(line, false);
				quests.push_back(std::move(e));
			}
		}
		{
			auto sk = Compass::Journal();
			std::vector<Compass::JournalQuest> done;
			for (auto& q : sk) (q.done ? done : quests).push_back(std::move(q));
			// (Noah, Nov 29: "also remove the Lore section since the echo alter and the book explain it")
			for (auto& q : done) quests.push_back(std::move(q));
		}
		logger::info("journal: ours - {} entries (quests), opened on {}", quests.size(), g_startTab.load() == 2 ? "SYSTEM" : "QUESTS");
	}
	openA = std::min(1.0f, openA + dt * 5.0f);
	dl->AddRectFilled({ 0, 0 }, size, IM_COL32(4, 2, 1, static_cast<int>(215 * openA)));
	TmIn in{ g_padMove.exchange(0), g_padAccept.exchange(0), g_padBack.exchange(0), g_padSide.exchange(0), g_wheel.exchange(0), g_padTab.exchange(0), g_padDel.exchange(0) };
	TmStick(in, dt);
	const ImVec2 cur = Cursor(size);
	bool click = a_clicks > 0;
	// pages over it: the party, Load
	if (g_partyOpen) {
		TallyPartyPanel(dl, size, click, false);
		if (in.backs > 0) g_partyOpen = false;
		return true;
	}
	if (page == 1) {
		if (!TmLoad(dl, size, static_cast<float>(ImGui::GetTime()), dt, openA, cur, click, in)) page = 0;
		return true;
	}
	if (ask) {
		// (Noah, Dec 2) the one QUIT: to the main menu or to the desktop
		const int r = TmChoose(dl, size, openA, "QUIT", "Anything since your last save is lost.", "MAIN MENU", "DESKTOP", cur, click, in, askFocus);
		if (r > 0) {
			const bool desk = r == 2;
			logger::info("journal: quit to the {}", desk ? "desktop" : "main menu");
			CloseJournal();
			Tasks::Add([desk] { if (auto* mn = RE::Main::GetSingleton()) { if (desk) mn->GetRuntimeData().quitGame = true; else mn->GetRuntimeData().resetGame = true; } });
			ask = 0;
		} else if (r == 0) ask = 0;
		return true;
	}
	// the tabs
	static constexpr const char* kTabs[3] = { "QUESTS", "STATS", "SYSTEM" };
	int tab = std::clamp(g_startTab.load(), 0, 2);
	if (in.tabs) tab = (tab + (in.tabs > 0 ? 1 : 2)) % 3, focus = 0;
	{
		const float ty = 5.2f * u;
		float total = 0;
		for (const char* t : kTabs) total += TMeasure(HF(), 1.25f * u, t, 0.4f).x + 4.0f * u;
		float x = W * 0.5f - total * 0.5f;
		for (int i = 0; i < 3; ++i) {
			const float tw = TMeasure(HF(), 1.25f * u, kTabs[i], 0.4f).x;
			bool hv = false;
			if (TmWord(dl, HF(), 1.25f * u, x + tw * 0.5f, ty, kTabs[i], i == tab, cur, click, 0.4f, openA, &hv)) tab = i, focus = 0, click = false;
			if (i == tab) dl->AddRectFilled({ x, ty + 1.75f * u }, { x + tw, ty + 1.88f * u }, Fade(kTAcc, openA));
			x += tw + 4.0f * u;
		}
		dl->AddRectFilledMultiColor({ W * 0.2f, ty + 2.6f * u }, { W * 0.5f, ty + 2.66f * u }, IM_COL32(220, 207, 185, 0), IM_COL32(220, 207, 185, 60), IM_COL32(220, 207, 185, 60), IM_COL32(220, 207, 185, 0));
		dl->AddRectFilledMultiColor({ W * 0.5f, ty + 2.6f * u }, { W * 0.8f, ty + 2.66f * u }, IM_COL32(220, 207, 185, 60), IM_COL32(220, 207, 185, 0), IM_COL32(220, 207, 185, 0), IM_COL32(220, 207, 185, 60));
	}
	g_startTab = tab;
	if (tab == 0) {
		// QUESTS (as Edge UI's): the list at the left under its sections, the chosen one's page at the right - its title, kind, a
		// carved rule, then its goals (or a lore page's text)
		// (Noah, Nov 29: "Make the window text centered evenly for both sides and make the text gold not orange") the list and the page
		// each half of the window, either side of the middle
		const float gap = 3.5f * u, L = W * 0.12f, lw = W * 0.5f - gap * 0.5f - L, top = 10.5f * u, rowH = 2.5f * u, headH = 2.0f * u, bottom = H - 5.0f * u;
		const float R = W * 0.5f + gap * 0.5f, rw = W * 0.88f - R;
		const int n = static_cast<int>(quests.size());
		if (n == 0) {
			TTextC(dl, Inter(), 1.0f * u, W * 0.5f, top + 3.0f * u, Fade(kTTxt, openA), "No quests under way.");
		} else {
			if (in.moves) qsel = std::clamp(qsel + in.moves, 0, n - 1);
			// the rows: a section's name before its first entry
			struct Line { int q; float y, h; };
			std::vector<Line> rows;
			float yy = 0;
			for (int i = 0; i < n; ++i) {
				if (i == 0 || quests[i].section != quests[i - 1].section) rows.push_back({ -1 - i, yy, headH }), yy += headH;
				rows.push_back({ i, yy, rowH }), yy += rowH;
			}
			const float view = bottom - top, maxScroll = std::max(0.0f, yy - view);
			if (in.wheel) qscroll = std::clamp(qscroll + in.wheel * rowH, 0.0f, maxScroll);
			for (const auto& r : rows) if (r.q == qsel) {   // (the chosen one kept in sight)
				if (r.y - qscroll < 0) qscroll = std::max(0.0f, r.y - headH);
				if (r.y + r.h - qscroll > view) qscroll = r.y + r.h - view;
			}
			qscroll = std::clamp(qscroll, 0.0f, maxScroll);
			static TmMouse mouse;
			mouse.Note(cur, in);
			// the list's panel: a dark glass with an ember edge, like the ring's
			dl->AddRectFilledMultiColor({ L - 1.2f * u, top - 1.0f * u }, { L + lw + 1.2f * u, bottom + 0.6f * u }, IM_COL32(20, 10, 6, static_cast<int>(150 * openA)), IM_COL32(20, 10, 6, static_cast<int>(90 * openA)), IM_COL32(20, 10, 6, static_cast<int>(90 * openA)), IM_COL32(20, 10, 6, static_cast<int>(150 * openA)));
			dl->AddLine({ L + lw + 1.2f * u, top - 1.0f * u }, { L + lw + 1.2f * u, bottom + 0.6f * u }, IM_COL32(241, 200, 110, static_cast<int>(70 * openA)), 1.0f);
			dl->PushClipRect({ L - 1.2f * u, top - 0.5f * u }, { L + lw + 1.2f * u, bottom }, true);
			for (const auto& r : rows) {
				const float y = top + r.y - qscroll;
				if (y < top - r.h || y > bottom) continue;
				if (r.q < 0) {   // a section's name, an ember rule after it
					const auto& sec = quests[-1 - r.q].section;
					TText(dl, HF(), 0.72f * u, { L + 0.4f * u, y + 0.55f * u }, Fade(kTGold, openA), sec, 0.35f);
					const float sx = L + 0.4f * u + TMeasure(HF(), 0.72f * u, sec, 0.35f).x + 0.8f * u;
					// (Noah, Nov 29: "make the lines in between the quests white")
					dl->AddRectFilledMultiColor({ sx, y + 1.0f * u }, { L + lw, y + 1.06f * u }, IM_COL32(255, 255, 255, static_cast<int>(140 * openA)), IM_COL32(255, 255, 255, 0), IM_COL32(255, 255, 255, 0), IM_COL32(255, 255, 255, static_cast<int>(140 * openA)));
					continue;
				}
				const int i = r.q;
				const bool over = mouse.on && cur.x >= L && cur.x <= L + lw && cur.y >= y && cur.y < y + rowH - 0.3f * u;
				if (over) qsel = i;
				const bool on = i == qsel;
				const auto& q = quests[i];
				if (on) {
					dl->AddRectFilledMultiColor({ L, y }, { L + lw, y + rowH - 0.3f * u }, IM_COL32(241, 200, 110, static_cast<int>(70 * openA)), IM_COL32(0, 0, 0, 0), IM_COL32(0, 0, 0, 0), IM_COL32(241, 200, 110, static_cast<int>(70 * openA)));
					dl->AddRectFilled({ L, y }, { L + 0.22f * u, y + rowH - 0.3f * u }, Fade(kTGold, openA));
				}
				const ImVec2 dc{ L + 1.1f * u, y + rowH * 0.42f };
				const float dr = 0.32f * u;
				if (q.active) dl->AddQuadFilled({ dc.x, dc.y - dr }, { dc.x + dr, dc.y }, { dc.x, dc.y + dr }, { dc.x - dr, dc.y }, Fade(kTEmb, openA));   // (on the compass)
				else if (q.done) dl->AddQuad({ dc.x, dc.y - dr }, { dc.x + dr, dc.y }, { dc.x, dc.y + dr }, { dc.x - dr, dc.y }, Fade(kTGold, openA * 0.6f), 0.07f * u);
				std::string t = q.title;
				while (t.size() > 4 && TMeasure(HF(), 1.0f * u, t, 0.03f).x > lw - 3.5f * u) t = t.substr(0, t.size() - 4) + "...";
				TText(dl, HF(), 1.0f * u, { L + 2.0f * u, y + 0.2f * u }, Fade(on ? kTInk : kTTxt, openA * (q.done ? 0.6f : 1.0f)), t, 0.03f);
				TText(dl, Inter(), 0.6f * u, { L + 2.0f * u, y + 1.3f * u }, Fade(kTLab, openA * 0.85f), q.kind);
				if (over && click) {
					if (on) in.accepts++;   // (a click on the one chosen: on or off the compass)
					click = false;
				}
			}
			dl->PopClipRect();
			if (maxScroll > 0) {   // (a thin ember scroll mark)
				const float bh = view * view / (yy + 1e-3f), by = top + (view - bh) * (qscroll / maxScroll);
				dl->AddRectFilled({ L + lw + 0.7f * u, by }, { L + lw + 0.95f * u, by + bh }, Fade(kTGold, openA * 0.6f), 0.1f * u);
			}
			qsel = std::clamp(qsel, 0, n - 1);
			auto& q = quests[qsel];
			const bool trackable = q.quest && !q.done;
			if (in.accepts > 0 && trackable) {
				q.active = !q.active;
				Compass::Track(q.quest, q.active);
				Forms::Play(gen::Sound::quest_step);
			}
			// the page: its title, kind and what accept does, a carved rule with a diamond at its heart
			TTextC(dl, HFB(), 1.6f * u, R + rw * 0.5f, top, Fade(kTGold, openA), Upper(q.title), 0.12f);
			TTextC(dl, HF(), 0.72f * u, R + rw * 0.5f, top + 2.2f * u, Fade(kTLab, openA), Upper(q.kind), 0.3f);
			// (Nov 29: "remove 'on the compass accept to take it off'") only whether it's done
			if (q.done) TTextC(dl, HF(), 0.62f * u, R + rw * 0.5f, top + 3.4f * u, Fade(kTGold, openA * 0.85f), "COMPLETED", 0.3f);
			{
				const float ry = top + 4.9f * u, mid = R + rw * 0.5f, d = 0.32f * u;
				dl->AddRectFilledMultiColor({ R, ry }, { mid - 1.0f * u, ry + 0.06f * u }, IM_COL32(220, 207, 185, 0), IM_COL32(220, 207, 185, static_cast<int>(70 * openA)), IM_COL32(220, 207, 185, static_cast<int>(70 * openA)), IM_COL32(220, 207, 185, 0));
				dl->AddRectFilledMultiColor({ mid + 1.0f * u, ry }, { R + rw, ry + 0.06f * u }, IM_COL32(220, 207, 185, static_cast<int>(70 * openA)), IM_COL32(220, 207, 185, 0), IM_COL32(220, 207, 185, 0), IM_COL32(220, 207, 185, static_cast<int>(70 * openA)));
				dl->AddQuadFilled({ mid, ry - d }, { mid + d, ry + 0.03f * u }, { mid, ry + d }, { mid - d, ry + 0.03f * u }, Fade(kTGold, openA));
			}
			float gy = top + 6.4f * u;
			auto wrap = [&](const std::string& a_s, float a_px, float a_w) {
				std::vector<std::string> lines(1);
				std::istringstream ws{ a_s };
				std::string wd;
				while (ws >> wd) {
					if (!lines.back().empty() && Measure(Inter(), a_px, lines.back() + " " + wd).x > a_w) lines.emplace_back();
					lines.back() += (lines.back().empty() ? "" : " ") + wd;
				}
				return lines;
			};
			if (!q.text.empty()) {   // its description (Skyrim's journal's paragraph)
				for (const auto& para : q.text) {
					for (const auto& ln : wrap(para, 0.92f * u, rw - 1.0f * u)) {
						if (gy > bottom) break;
						TText(dl, Inter(), 0.92f * u, { R, gy }, Fade(kTTxt, openA), ln);
						gy += 1.32f * u;
					}
					gy += 0.7f * u;
				}
			}
			if (!q.goals.empty()) {
				TText(dl, HF(), 0.72f * u, { R, gy }, Fade(kTGold, openA), q.done ? "WHAT WAS DONE" : "OBJECTIVES", 0.35f);
				gy += 1.6f * u;
			}
			for (const auto& [goal, done] : q.goals) {
				const float r = 0.3f * u;
				const ImVec2 dc{ R + 0.4f * u, gy + 0.6f * u };
				if (done) dl->AddQuad({ dc.x, dc.y - r }, { dc.x + r, dc.y }, { dc.x, dc.y + r }, { dc.x - r, dc.y }, Fade(kTGold, openA * 0.6f), 0.07f * u);
				else dl->AddQuadFilled({ dc.x, dc.y - r }, { dc.x + r, dc.y }, { dc.x, dc.y + r }, { dc.x - r, dc.y }, Fade(kTGold, openA));
				for (const auto& ln : wrap(goal, 0.95f * u, rw - 2.0f * u)) {
					TText(dl, Inter(), 0.95f * u, { R + 1.4f * u, gy }, Fade(done ? kTLab : kTInk, openA * (done ? 0.7f : 1.0f)), ln);
					if (done) dl->AddLine({ R + 1.4f * u, gy + 0.62f * u }, { R + 1.4f * u + Measure(Inter(), 0.95f * u, ln).x, gy + 0.62f * u }, Fade(kTLab, openA * 0.6f), 1.0f);
					gy += 1.35f * u;
				}
				gy += 0.55f * u;
				if (gy > bottom) break;
			}
		}
	} else if (tab == 1) {
		// STATS: you, the Curse, your records - each a number over its name
		auto* p = RE::PlayerCharacter::GetSingleton();
		const auto rec = Stats::Lifetime();
		int freed = 0;
		for (int t = 0; t < static_cast<int>(gen::kTowns.size()); ++t) freed += Curse::Freed(t) ? 1 : 0;
		auto* cal = RE::Calendar::GetSingleton();
		const int days = cal && cal->gameDaysPassed ? static_cast<int>(cal->gameDaysPassed->value) : 0;
		const int cls = Classes::Get();
		struct Fig { const char* name; std::string v; };
		const std::string you = p && p->GetName() ? std::string(p->GetName()) : std::string("You");
		const std::string race = p && p->GetRace() && p->GetRace()->GetName() ? std::string(p->GetRace()->GetName()) : std::string();
		TTextC(dl, HFB(), 1.9f * u, W * 0.5f, 10.0f * u, Fade(kTInk, openA), Upper(you), 0.12f);
		TTextC(dl, HF(), 0.8f * u, W * 0.5f, 12.6f * u, Fade(kTLab, openA), Upper((cls >= 0 ? std::string(Classes::Name(cls)) + "  \xC2\xB7  " : std::string()) + race + fmt::format("  \xC2\xB7  LEVEL {}", p ? p->GetLevel() : 0)), 0.3f);
		// (Noah, Nov 28: "Make sure the base Skyrim information as well as my mods information is visible") Skyrim's own first - your
		// health, magicka, stamina, armour, what you carry, your gold and dragon souls, your best skills - then the Curse's
		auto* avo = p ? p->AsActorValueOwner() : nullptr;
		auto av = [&](RE::ActorValue a) { return avo ? avo->GetActorValue(a) : 0.0f; };
		auto avMax = [&](RE::ActorValue a) { return avo ? avo->GetPermanentActorValue(a) : 0.0f; };
		auto of = [](float a, float b) { return fmt::format("{} / {}", static_cast<int>(std::lround(a)), static_cast<int>(std::lround(b))); };
		std::vector<std::pair<float, std::string>> skills;
		for (int a = static_cast<int>(RE::ActorValue::kOneHanded); a <= static_cast<int>(RE::ActorValue::kEnchanting); ++a) {
			const char* nm = RE::ActorValueList::GetActorValueName(static_cast<RE::ActorValue>(a));
			skills.emplace_back(av(static_cast<RE::ActorValue>(a)), nm ? Upper(std::string(nm)) : std::string("SKILL"));
		}
		std::stable_sort(skills.begin(), skills.end(), [](const auto& x, const auto& y) { return x.first > y.first; });
		std::vector<Fig> best;
		for (int i = 0; i < 4 && i < static_cast<int>(skills.size()); ++i) best.push_back({ "", Num(static_cast<int>(skills[i].first)) });
		static std::array<std::string, 4> bestName;
		for (int i = 0; i < static_cast<int>(best.size()); ++i) bestName[i] = skills[i].second, best[i].name = bestName[i].c_str();
		const std::vector<std::pair<const char*, std::vector<Fig>>> groups = {
			{ "SKYRIM", { { "HEALTH", of(av(RE::ActorValue::kHealth), avMax(RE::ActorValue::kHealth)) }, { "MAGICKA", of(av(RE::ActorValue::kMagicka), avMax(RE::ActorValue::kMagicka)) },
			              { "STAMINA", of(av(RE::ActorValue::kStamina), avMax(RE::ActorValue::kStamina)) }, { "ARMOUR", Num(static_cast<int>(av(RE::ActorValue::kDamageResist))) } } },
			{ "", { { "CARRYING", of(av(RE::ActorValue::kInventoryWeight), av(RE::ActorValue::kCarryWeight)) }, { "GOLD", Num(p ? p->GetGoldAmount() : 0) },
			        { "DRAGON SOULS", Num(static_cast<int>(av(RE::ActorValue::kDragonSouls))) }, { "DAYS PASSED", Num(days) } } },
			{ "YOUR BEST SKILLS", best },
			{ "THE CURSE", { { "NIGHT", Num(s.round) }, { "CITIES FREED", fmt::format("{} of {}", freed, gen::kTowns.size()) }, { "CURSED ESSENCE", Num(s.points) }, { "CLASS SET", Classes::Get() >= 0 && Kit::ArmourTier(Classes::Get()) >= 0 ? fmt::format("TIER {}", Kit::ArmourTier(Classes::Get())) : std::string("-") } } },
			{ "RECORDS", { { "BEST NIGHT", Num(rec.bestNight) }, { "NIGHTS SURVIVED", Num(rec.nights) }, { "KILLS", Num(rec.kills) }, { "TRIALS COMPLETED", Num(rec.trials) } } },
			{ "", { { "BEST STREAK", Num(rec.bestStreak) }, { "MINI-BOSSES", Num(rec.minis) }, { "WONDERS WON", Num(rec.wonders) }, { "PATH SECRETS", Num(rec.quests) } } },
		};
		const float L = W * 0.5f - 25.5f * u, tw = 51.0f * u, cw = tw / 4.0f;
		float y = 15.0f * u;
		for (const auto& [head, figs] : groups) {
			if (*head) {
				TText(dl, HF(), 0.9f * u, { L, y }, Fade(kTAcc, openA), head, 0.3f);
				y += 1.5f * u;
				dl->AddLine({ L, y }, { L + tw, y }, IM_COL32(220, 207, 185, static_cast<int>(42 * openA)), 1.0f);
				y += 1.0f * u;
			}
			for (int i = 0; i < static_cast<int>(figs.size()); ++i) {
				const float cx = L + cw * (static_cast<float>(i) + 0.5f);
				if (i > 0) dl->AddLine({ L + cw * i, y + 0.2f * u }, { L + cw * i, y + 3.2f * u }, IM_COL32(220, 207, 185, static_cast<int>(26 * openA)), 1.0f);
				TTextC(dl, HFB(), 1.55f * u, cx, y, Fade(kTInk, openA), figs[i].v);
				TTextC(dl, HF(), 0.6f * u, cx, y + 1.95f * u, Fade(kTLab, openA * 0.9f), figs[i].name, 0.35f);
			}
			y += 3.7f * u;
		}
		// (Noah, Dec 14: "it says 'your skills: the ring (Circle/B, or Tab - Skills' I'm not sure what this means so please remove that")
	} else {
		// SYSTEM
		std::string why;
		const bool maySave = Director::MayRest(why);
		struct Row { const char* text; int what; bool dim; };
		// (Noah, Dec 2: "fix the text alignment on the quit buttons ... just make it one centered quit button on the bottom") six tiles in
		// two columns, then one QUIT centred under them - it asks: the main menu or the desktop
		const Row rows[7] = { { "RESUME", 0, false }, { "SAVE", 1, !maySave }, { "LOAD", 2, false }, { "SETTINGS", 3, false }, { "MOD CONFIGURATION", 4, false },
			{ "CO-OP PARTY", 5, !Net::Available() }, { "QUIT", 6, false } };
		// (Noah, Nov 29: "This window could look better instead of a bunch of words stacked on eachother") eight tiles in two columns,
		// each with its carved glyph, its name and a line on what it does; up / down a row, left / right a column
		for (int m = in.moves; m != 0; m += m > 0 ? -1 : 1) {   // (a row at a time: from the bottom row down to QUIT, from QUIT up to the left tile)
			if (m > 0) focus = focus >= 4 ? 6 : focus + 2;
			else focus = focus == 6 ? 4 : std::max(focus - 2, focus % 2);
		}
		if (in.sides && focus < 6) focus = std::clamp(focus + (in.sides > 0 ? 1 : -1), 0, 5);
		static TmMouse mouse;
		mouse.Note(cur, in);
		static constexpr const char* kSub[7] = { "Back to Skyrim", "Write a new save", "Your saves", "Display, sound and controls", "Every mod's own pages",
			"Play the nights with friends", "To the main menu or the desktop" };
		const float tw = 19.0f * u, th = 4.2f * u, tg = 1.2f * u;
		const float gx = W * 0.5f - tw - tg * 0.5f, gy = H * 0.24f;
		auto glyph = [&](int a_i, ImVec2 c, float r, ImU32 col) {
			const float w = std::max(1.0f, 0.12f * r);
			switch (a_i) {
			case 0: dl->AddTriangleFilled({ c.x - r * 0.45f, c.y - r * 0.6f }, { c.x - r * 0.45f, c.y + r * 0.6f }, { c.x + r * 0.6f, c.y }, col); break;   // resume
			case 1: dl->AddRect({ c.x - r * 0.6f, c.y - r * 0.6f }, { c.x + r * 0.6f, c.y + r * 0.6f }, col, 0.1f * r, 0, w); dl->AddRectFilled({ c.x - r * 0.3f, c.y - r * 0.6f }, { c.x + r * 0.3f, c.y - r * 0.15f }, col); break;   // save
			case 2: dl->AddRect({ c.x - r * 0.65f, c.y - r * 0.4f }, { c.x + r * 0.65f, c.y + r * 0.55f }, col, 0.1f * r, 0, w); dl->AddLine({ c.x - r * 0.65f, c.y - r * 0.4f }, { c.x - r * 0.2f, c.y - r * 0.65f }, col, w); dl->AddLine({ c.x - r * 0.2f, c.y - r * 0.65f }, { c.x + r * 0.1f, c.y - r * 0.4f }, col, w); break;   // load
			case 3: dl->AddCircle(c, r * 0.42f, col, 20, w); for (int k2 = 0; k2 < 8; ++k2) { const float an = k2 * 0.785f; dl->AddLine({ c.x + std::cos(an) * r * 0.5f, c.y + std::sin(an) * r * 0.5f }, { c.x + std::cos(an) * r * 0.72f, c.y + std::sin(an) * r * 0.72f }, col, w * 1.6f); } break;   // settings
			case 4: for (int k2 = 0; k2 < 3; ++k2) { const float yy = c.y - r * 0.45f + k2 * r * 0.45f; dl->AddLine({ c.x - r * 0.6f, yy }, { c.x + r * 0.6f, yy }, col, w); dl->AddCircleFilled({ c.x + (k2 == 1 ? r * 0.3f : -r * 0.25f), yy }, r * 0.14f, col, 10); } break;   // mod configuration
			case 5: dl->AddCircleFilled({ c.x - r * 0.3f, c.y - r * 0.25f }, r * 0.2f, col, 12); dl->AddCircleFilled({ c.x + r * 0.3f, c.y - r * 0.25f }, r * 0.2f, col, 12); dl->PathArcTo({ c.x - r * 0.3f, c.y + r * 0.45f }, r * 0.32f, 3.1416f, 6.2832f, 10); dl->PathFillConvex(col); dl->PathArcTo({ c.x + r * 0.3f, c.y + r * 0.45f }, r * 0.32f, 3.1416f, 6.2832f, 10); dl->PathFillConvex(col); break;   // party
			default: dl->AddRect({ c.x - r * 0.6f, c.y - r * 0.6f }, { c.x + r * 0.15f, c.y + r * 0.6f }, col, 0, 0, w); dl->AddLine({ c.x - r * 0.1f, c.y }, { c.x + r * 0.65f, c.y }, col, w); dl->AddTriangleFilled({ c.x + r * 0.7f, c.y }, { c.x + r * 0.4f, c.y - r * 0.25f }, { c.x + r * 0.4f, c.y + r * 0.25f }, col); break;   // quit (a door)
			}
		};
		for (int i = 0; i < 7; ++i) {
			const ImVec2 a = i < 6 ? ImVec2{ gx + (i % 2) * (tw + tg), gy + (i / 2) * (th + tg) } : ImVec2{ W * 0.5f - tw * 0.5f, gy + 3 * (th + tg) }, b{ a.x + tw, a.y + th };
			const bool hv = mouse.on && cur.x >= a.x && cur.x <= b.x && cur.y >= a.y && cur.y <= b.y;
			if (hv) focus = i;
			const bool on = i == focus, dim = rows[i].dim;
			const float al = openA * (dim ? 0.45f : 1.0f);
			dl->AddRectFilledMultiColor(a, b, IM_COL32(24, 14, 8, static_cast<int>((on ? 215 : 160) * openA)), IM_COL32(24, 14, 8, static_cast<int>(120 * openA)), IM_COL32(24, 14, 8, static_cast<int>(120 * openA)), IM_COL32(24, 14, 8, static_cast<int>((on ? 215 : 160) * openA)));
			dl->AddRect(a, b, Fade(kTGold, (on ? 0.85f : 0.25f) * openA), 0.25f * u, 0, on ? 0.09f * u : 0.05f * u);
			if (on) dl->AddRectFilled({ a.x, a.y + 0.6f * u }, { a.x + 0.18f * u, b.y - 0.6f * u }, Fade(kTGold, openA));
			const ImVec2 gc{ a.x + 2.4f * u, (a.y + b.y) * 0.5f };
			dl->AddCircle(gc, 1.35f * u, Fade(kTGold, (on ? 0.7f : 0.35f) * al), 32, 0.05f * u);
			glyph(i, gc, 0.85f * u, Fade(on ? kTInk : kTGold, al));
			{   // its name, shrunk to fit inside the tile if it is ever too long for it (never past its edge)
				float px = 1.05f * u;
				while (px > 0.6f * u && TMeasure(HF(), px, rows[i].text, 0.25f).x > tw - 5.6f * u) px *= 0.95f;
				TText(dl, HF(), px, { a.x + 4.6f * u, a.y + 0.75f * u + (1.05f * u - px) * 0.5f }, Fade(on ? kTInk : kTTxt, al), rows[i].text, 0.25f);
			}
			const std::string sub = i == 1 && dim && !why.empty() ? why : i == 5 && dim ? std::string("Not available here") : std::string(kSub[i]);
			TText(dl, Inter(), 0.62f * u, { a.x + 4.6f * u, a.y + 2.35f * u }, Fade(kTLab, al), sub);
			const bool hit = hv && click;
			if (hit) click = false;
			if (hit || (in.accepts > 0 && i == focus)) {
				in.accepts = 0;
				switch (rows[i].what) {
				case 0: CloseJournal(); break;
				case 1:
					if (!maySave) { Hud::Banner(why.empty() ? std::string("You can't save now") : why, 3.0f); break; }
					Tasks::Add([] {
						auto* pl = RE::PlayerCharacter::GetSingleton();
						auto* sl = RE::BGSSaveLoadManager::GetSingleton();
						if (!pl || !sl) return;
						const auto t = std::time(nullptr);
						std::tm lt{};
						localtime_s(&lt, &t);
						char stamp[32];
						std::strftime(stamp, sizeof(stamp), "%Y%m%d-%H%M%S", &lt);
						const std::string name = fmt::format("CurseOfAlduin - {} - Save - {}", pl->GetName(), stamp);
						sl->Save(name.c_str());
						Hud::Banner("GAME SAVED", 2.5f);
						logger::info("journal: saved '{}'", name);
					});
					break;
				case 2: page = 1, RequestSaves(); break;
				case 3: g_tmGame = true; break;
				case 4: g_journalRaw = true, g_rawFresh = true, logger::info("journal: Mod Configuration pressed - straight to our settings"); break;
				case 5: if (Net::Available()) g_partyOpen = true, g_partyFocus = 0; break;
				default: ask = 1, askFocus = 0; break;   // (QUIT: the question)
				}
			}
		}
	}
	if (in.backs > 0) CloseJournal();
	return true;
}
