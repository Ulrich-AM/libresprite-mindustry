// gradient settings for the native line tool
class ContextBar::GradientField : public Button {
public:
  GradientField() : Button("Gradient...") { setup_mini_font(this); }
protected:
  void onClick(Event& ev) override {
    Button::onClick(ev);
    auto& options=tools::gradientOptions();
    Window window(Window::WithTitleBar,"Line Tool Gradient");
    Box* content=new Box(VERTICAL);
    auto* enabled=new CheckBox("Enable gradient mode");
    enabled->setSelected(options.enabled);
    content->addChild(enabled);
    auto* mode=new ComboBox;
    for (const char* s : {"Linear","Radial","Angular (seamless)","Cone lighting"})
      mode->addItem(s);
    mode->setSelectedItemIndex(int(options.mode));
    auto* scope=new ComboBox;
    for (const char* s : {"Selection, or circle if none","Circle (intersect selection)","Canvas (respect selection)"})
      scope->addItem(s);
    scope->setSelectedItemIndex(options.scope);
    auto* material=new CheckBox("Use selected 3D Paint material");
    material->setSelected(options.useMaterial);
    auto* smooth=new CheckBox("Smooth interpolation (off = exact shades)");
    smooth->setSelected(options.smooth);
    auto* reverse=new CheckBox("Reverse colors");
    reverse->setSelected(options.reverse);
    auto* alpha=new CheckBox("Only existing nontransparent pixels (preserve alpha)");
    alpha->setSelected(options.opaqueOnly);
    auto* colors=new Entry(180,"%s",tools::Paint3DPaletteDatabase::aliasText(options.colors).c_str());
    auto* rotation=new Entry(12,"%s",std::to_string(options.rotation).c_str());
    auto* repeat=new Entry(5,"%s",std::to_string(options.repeat).c_str());
    auto* falloff=new Entry(12,"%s",std::to_string(options.falloff).c_str());
    auto row=[&](const char* title,Widget* field) {
      auto* line=new Box(HORIZONTAL);
      line->addChild(new Label(title));
      line->addChild(field);
      field->setExpansive(true);
      content->addChild(line);
    };
    row("Type",mode); row("Area",scope);
    content->addChild(material);
    content->addChild(new Label("Custom colors: comma-separated hex, dark to light"));
    colors->setMinSize(gfx::Size(310*guiscale(),0));
    content->addChild(colors);
    content->addChild(smooth); content->addChild(reverse); content->addChild(alpha);
    row("Rotation offset (degrees)",rotation);
    row("Repetitions (1-12)",repeat);
    row("Falloff (0.1-10)",falloff);
    content->addChild(new Label("Drag from center to edge; direction controls angle."));
    auto* buttons=new Box(HORIZONTAL);
    auto* ok=new Button("Apply settings"); auto* cancel=new Button("Cancel");
    buttons->addChild(ok); buttons->addChild(cancel);
    content->addChild(buttons); window.addChild(content);
    ok->Click.connect([&](Event&) {
      auto next=options;
      try {
        size_t p=0;
        const auto a=tools::Paint3DPaletteDatabase::trim(rotation->text());
        next.rotation=std::stod(a,&p);
        if (p!=a.size() || !std::isfinite(next.rotation)) throw 1;
        next.rotation=std::fmod(next.rotation,360.0);
        const auto b=tools::Paint3DPaletteDatabase::trim(repeat->text());
        next.repeat=std::stoi(b,&p);
        if (p!=b.size() || next.repeat<1 || next.repeat>12) throw 1;
        const auto c=tools::Paint3DPaletteDatabase::trim(falloff->text());
        next.falloff=std::stod(c,&p);
        if (p!=c.size() || !std::isfinite(next.falloff) ||
            next.falloff<0.1 || next.falloff>10) throw 1;
      } catch (...) {
        Alert::show("Enter valid rotation, repetitions (1-12), and falloff (0.1-10).");
        return;
      }
      std::vector<uint32_t> custom;
      if (!tools::Paint3DPaletteDatabase::parseAliases(colors->text(),custom) ||
          custom.size()<2 || custom.size()>16) {
        if (!material->isSelected()) {
          Alert::show("Enter 2 to 16 six-digit hex colors separated by commas.");
          return;
        }
      } else next.colors=custom;
      next.enabled=enabled->isSelected(); next.mode=tools::GradientMode(mode->getSelectedItemIndex());
      next.scope=scope->getSelectedItemIndex(); next.useMaterial=material->isSelected();
      next.smooth=smooth->isSelected(); next.reverse=reverse->isSelected();
      next.opaqueOnly=alpha->isSelected();
      options=next;
      window.closeWindow(ok);
    });
    cancel->Click.connect([&](Event&) { window.closeWindow(cancel); });
    window.openWindowInForeground();
    setText(options.enabled?"Gradient: ON":"Gradient...");
    releaseFocus();
  }
};
