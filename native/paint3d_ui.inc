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

    // Never destroy dropdown items during ordinary toolbar refresh.
    if (stored == m_cachedPaletteData &&
        getItemCount() == (int)db.sets.size()) {
      if (getSelectedItemIndex() != index) {
        m_refreshing = true;
        setSelectedItemIndex(index);
        m_refreshing = false;
      }
      return;
    }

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
  constexpr int maxShades = tools::Paint3DPaletteDatabase::kMaxShades;
  constexpr int minShades = tools::Paint3DPaletteDatabase::kMinShades;

  Window window(Window::WithTitleBar, "3D Paint Palette Sets");
  Box* content = new Box(VERTICAL);
  ComboBox* choose = new ComboBox;
  content->addChild(new Label("Palette set"));
  content->addChild(choose);

  Entry* name = new Entry(60, "%s", "");
  ComboBox* shadeCount = new ComboBox;
  for (int count = minShades; count <= maxShades; ++count)
    shadeCount->addItem(std::to_string(count));

  auto headerRow = new Box(HORIZONTAL);
  headerRow->addChild(new Label("Name"));
  headerRow->addChild(name);
  headerRow->addChild(new Label("Shade slots"));
  headerRow->addChild(shadeCount);
  content->addChild(headerRow);
  content->addChild(new Label("Darkest to lightest. Aliases are optional comma-separated hex colors."));

  std::array<Entry*, maxShades> colors;
  std::array<Entry*, maxShades> extras;
  std::array<Box*, maxShades> shadeRows;
  for (int i = 0; i < maxShades; ++i) {
    colors[i] = new Entry(8, "%s", "");
    extras[i] = new Entry(250, "%s", "");
    colors[i]->setMinSize(gfx::Size(95*guiscale(), 0));
    extras[i]->setMinSize(gfx::Size(170*guiscale(), 0));

    Box* line = new Box(HORIZONTAL);
    std::string label = "Shade " + std::to_string(i+1);
    if (i == 0) label += " (dark)";
    if (i == maxShades-1) label += " (light)";
    line->addChild(new Label(label));
    line->addChild(colors[i]);
    line->addChild(new Label("Aliases"));
    line->addChild(extras[i]);
    content->addChild(line);
    shadeRows[i] = line;
  }
  content->addChild(new Label("Unknown pixels use the first middle shade (slot 3 of 6)."));
  content->addChild(new Label("Save changes before selecting a different palette set."));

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

  // Keep room for all eight rows, so changing the shade count does not
  // resize a live modal window while its dropdown popup is handling a click.
  window.setMinSize(gfx::Size(500*guiscale(), 415*guiscale()));

  bool loading = false;
  bool changed = false;
  int currentCount = minShades;

  auto showRows = [&](int count) {
    for (int i = 0; i < maxShades; ++i)
      shadeRows[i]->setVisible(i < count);
    window.layout();
  };

  auto readCurrent = [&](tools::Paint3DSet& result) {
    result.name = tools::Paint3DPaletteDatabase::trim(name->text());
    result.shades.resize(currentCount);
    result.aliases.resize(currentCount);
    bool valid = true;
    for (int i = 0; i < currentCount; ++i) {
      if (!tools::Paint3DPaletteDatabase::parseHex(
          tools::Paint3DPaletteDatabase::trim(colors[i]->text()),
          result.shades[i]))
        valid = false;
      if (!tools::Paint3DPaletteDatabase::parseAliases(
          extras[i]->text(), result.aliases[i]))
        valid = false;
    }
    return valid;
  };

  auto fillColors = [&](const tools::Paint3DSet& set) {
    const int n = (int)set.shades.size();
    for (int i = 0; i < maxShades; ++i) {
      if (i < n) {
        colors[i]->setText(tools::Paint3DPaletteDatabase::hex(set.shades[i]));
        extras[i]->setText(tools::Paint3DPaletteDatabase::aliasText(set.aliases[i]));
      }
      else {
        colors[i]->setText("");
        extras[i]->setText("");
      }
    }
    currentCount = n;
  };

  auto select = [&](int index) {
    if (index < 0 || index >= (int)db.sets.size())
      return;
    loading = true;
    const auto& set = db.sets[index];
    name->setText(set.name);
    fillColors(set);
    shadeCount->setSelectedItemIndex(currentCount-minShades);
    showRows(currentCount);
    loading = false;
  };

  auto refresh = [&](int index) {
    loading = true;
    choose->closeListBox();
    choose->removeAllItems();
    for (const auto& set : db.sets)
      choose->addItem(set.name);
    if (index >= (int)db.sets.size()) index = (int)db.sets.size()-1;
    if (index < 0) index = 0;
    choose->setSelectedItemIndex(index);
    loading = false;
    select(index);
  };

  choose->Change.connect([&]() {
    if (!loading)
      select(choose->getSelectedItemIndex());
  });

  shadeCount->Change.connect([&]() {
    if (loading)
      return;
    const int nextCount = shadeCount->getSelectedItemIndex()+minShades;
    if (nextCount < minShades || nextCount > maxShades ||
        nextCount == currentCount)
      return;

    // Resample the edited colors in the dialog and preserve previous shades
    // as recognized aliases. Invalid unfinished edits stay in place.
    tools::Paint3DSet before;
    if (readCurrent(before)) {
      const auto resized =
        tools::Paint3DPaletteDatabase::resizeSet(before, nextCount);
      fillColors(resized);
    }
    else {
      for (int i = currentCount; i < nextCount; ++i) {
        colors[i]->setText(colors[currentCount-1]->text());
        extras[i]->setText("");
      }
      currentCount = nextCount;
    }
    showRows(currentCount);
  });

  save->Click.connect([&](Event&) {
    int index = choose->getSelectedItemIndex();
    if (index < 0 || index >= (int)db.sets.size())
      return;

    tools::Paint3DSet updated;
    if (!readCurrent(updated)) {
      Alert::show("Use six-digit hex colors, e.g. #B42222. Separate aliases with commas.");
      return;
    }
    if (updated.name.empty() ||
        updated.name.find_first_of("|;") != std::string::npos) {
      Alert::show("A palette name cannot be empty or contain | or ;");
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
