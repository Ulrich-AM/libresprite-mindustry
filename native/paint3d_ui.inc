//context bar controls for 3d paint

class ContextBar::Paint3DToggleField : public CheckBox {
public:
  Paint3DToggleField() : CheckBox("3D Paint") {
    setup_mini_font(this);
    setSelected(Preferences::instance().paint3d.enabled());
  }

protected:
  void onClick(Event& ev) override {
    CheckBox::onClick(ev);
    Preferences::instance().paint3d.enabled(isSelected());
    releaseFocus();
  }
};

class ContextBar::Paint3DSetField : public ComboBox {
public:
  Paint3DSetField() : m_refreshing(false) {
    refresh();
  }

  void refresh() {
    auto& pref = Preferences::instance().paint3d;
    const std::string stored = pref.paletteData();
    auto db = tools::Paint3DPaletteDatabase::fromString(stored);

    int index = pref.selectedSet();
    if (index < 0 || index >= (int)db.sets.size())
      index = 0;

    // Do not delete palette items on every context bar refresh.
    // When a dropdown is open, the popup is holding these same widgets.
    if (stored == m_cachedPaletteData &&
        getItemCount() == (int)db.sets.size()) {
      if (getSelectedItemIndex() != index) {
        m_refreshing = true;
        setSelectedItemIndex(index);
        m_refreshing = false;
      }
      return;
    }

    // A palette edit can change the set list, so close the popup before
    // deleting the items it references.
    closeListBox();
    m_refreshing = true;
    removeAllItems();
    for (const auto& set : db.sets)
      addItem(set.name);
    setSelectedItemIndex(index);
    m_cachedPaletteData = stored;
    m_refreshing = false;
  }

protected:
  void onChange() override {
    ComboBox::onChange();
    if (!m_refreshing && getSelectedItemIndex() >= 0)
      Preferences::instance().paint3d.selectedSet(getSelectedItemIndex());
  }

private:
  bool m_refreshing;
  std::string m_cachedPaletteData;
};

static bool paint3d_edit_set_dialog()
{
  auto& pref = Preferences::instance().paint3d;
  auto db = tools::Paint3DPaletteDatabase::fromString(pref.paletteData());

  Window window(Window::WithTitleBar, "3D Paint Palette Sets");
  Box* content = new Box(VERTICAL);
  ComboBox* choose = new ComboBox;
  content->addChild(new Label("Palette set"));
  content->addChild(choose);

  Entry* name = new Entry(60, "%s", "");
  Entry* shadow = new Entry(8, "%s", "");
  Entry* midtone = new Entry(8, "%s", "");
  Entry* highlight = new Entry(8, "%s", "");
  Entry* shadowExtras = new Entry(250, "%s", "");
  Entry* midtoneExtras = new Entry(250, "%s", "");
  Entry* highlightExtras = new Entry(250, "%s", "");

  auto row = [&](const char* title, Entry* field) {
    Box* line = new Box(HORIZONTAL);
    line->addChild(new Label(title));
    field->setMinSize(gfx::Size(160*guiscale(), 0));
    line->addChild(field);
    content->addChild(line);
  };

  row("Name", name);
  row("Shadow", shadow);
  row("Midtone", midtone);
  row("Highlight", highlight);
  content->addChild(new Label("Optional aliases (comma-separated hex colors)"));
  row("Shadow aliases", shadowExtras);
  row("Midtone aliases", midtoneExtras);
  row("Highlight aliases", highlightExtras);
  content->addChild(new Label("Unregistered pixels are painted with the selected midtone"));

  Box* buttons = new Box(HORIZONTAL);
  Button* save = new Button("Save set");
  Button* create = new Button("New set");
  Button* remove = new Button("Delete");
  Button* close = new Button("Close");
  buttons->addChild(save);
  buttons->addChild(create);
  buttons->addChild(remove);
  buttons->addChild(close);
  content->addChild(buttons);
  window.addChild(content);

  bool loading = false;
  bool changed = false;

  auto select = [&](int index) {
    if (index < 0 || index >= (int)db.sets.size())
      return;
    const auto& set = db.sets[index];
    name->setText(set.name);
    shadow->setText(tools::Paint3DPaletteDatabase::hex(set.shades[0]));
    midtone->setText(tools::Paint3DPaletteDatabase::hex(set.shades[1]));
    highlight->setText(tools::Paint3DPaletteDatabase::hex(set.shades[2]));
    shadowExtras->setText(tools::Paint3DPaletteDatabase::aliasText(set.aliases[0]));
    midtoneExtras->setText(tools::Paint3DPaletteDatabase::aliasText(set.aliases[1]));
    highlightExtras->setText(tools::Paint3DPaletteDatabase::aliasText(set.aliases[2]));
  };

  auto refresh = [&](int index) {
    loading = true;
    choose->removeAllItems();
    for (const auto& set : db.sets)
      choose->addItem(set.name);
    if (index >= (int)db.sets.size()) index = (int)db.sets.size()-1;
    if (index < 0) index = 0;
    choose->setSelectedItemIndex(index);
    select(index);
    loading = false;
  };

  choose->Change.connect([&]() {
    if (!loading)
      select(choose->getSelectedItemIndex());
  });

  save->Click.connect([&](Event&) {
    int index = choose->getSelectedItemIndex();
    if (index < 0 || index >= (int)db.sets.size())
      return;

    tools::Paint3DSet updated;
    updated.name = tools::Paint3DPaletteDatabase::trim(name->text());
    if (updated.name.empty() || updated.name.find_first_of("|;") != std::string::npos) {
      Alert::show("A palette name cannot be empty or contain | or ;");
      return;
    }

    Entry* fields[] = {shadow, midtone, highlight};
    Entry* extras[] = {shadowExtras, midtoneExtras, highlightExtras};
    bool valid = true;
    for (int i = 0; i < 3; ++i) {
      valid = tools::Paint3DPaletteDatabase::parseHex(
        tools::Paint3DPaletteDatabase::trim(fields[i]->text()),
        updated.shades[i]) && valid;
      valid = tools::Paint3DPaletteDatabase::parseAliases(
        extras[i]->text(), updated.aliases[i]) && valid;
    }
    if (!valid) {
      Alert::show("Use six-digit hex colors, e.g. #B42222. Separate aliases with commas.");
      return;
    }

    db.sets[index] = updated;
    pref.paletteData(db.serialize());
    pref.selectedSet(index);
    changed = true;
    refresh(index);
  });

  create->Click.connect([&](Event&) {
    if (db.sets.size() >= 32) {
      Alert::show("A maximum of 32 palette sets is supported.");
      return;
    }
    tools::Paint3DSet next = db.sets[std::max(0, choose->getSelectedItemIndex())];
    next.name = "New Set";
    db.sets.push_back(next);
    pref.paletteData(db.serialize());
    const int index = (int)db.sets.size()-1;
    pref.selectedSet(index);
    changed = true;
    refresh(index);
  });

  remove->Click.connect([&](Event&) {
    if (db.sets.size() <= 1) {
      Alert::show("At least one palette set must remain.");
      return;
    }
    int index = choose->getSelectedItemIndex();
    if (index < 0 || index >= (int)db.sets.size()) return;
    db.sets.erase(db.sets.begin()+index);
    pref.paletteData(db.serialize());
    pref.selectedSet(std::min(index, (int)db.sets.size()-1));
    changed = true;
    refresh(pref.selectedSet());
  });

  close->Click.connect([&](Event&) {
    window.closeWindow(close);
  });

  int initial = pref.selectedSet();
  if (initial < 0 || initial >= (int)db.sets.size()) initial = 0;
  refresh(initial);
  window.openWindowInForeground();
  return changed;
}

class ContextBar::Paint3DEditField : public Button {
public:
  Paint3DEditField(Paint3DSetField* setField)
    : Button("Sets...")
    , m_setField(setField) {
    setup_mini_font(this);
  }

protected:
  void onClick(Event& ev) override {
    Button::onClick(ev);
    paint3d_edit_set_dialog();
    m_setField->refresh();
    releaseFocus();
  }

private:
  Paint3DSetField* m_setField;
};
