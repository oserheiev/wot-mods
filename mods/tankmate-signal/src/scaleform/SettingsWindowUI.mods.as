      // These members extend the client's SettingsWindowUI, preserving its art
      // and all stock tab handlers. The build tool injects them into that class.
      private var tankmatePane:Sprite;
      private var tankmateContent:Sprite;
      private var frontlineContent:Sprite;
      private var frontlineState:Object;
      private var frontlineDistance:DropdownMenu;
      private var frontlineStyle:DropdownMenu;
      private var frontlineDistanceLabel:TextField;
      private var frontlineStyleLabel:TextField;
      private var frontlineError:TextField;
      private var frontlineWelcome:SoundButtonEx;
      private var frontlineEnabled:CheckBox;
      private var wwiiFactsWelcome:SoundButtonEx;
      private var wwiiFactsContent:Sprite;
      private var wwiiFactsState:Object;
      private var wwiiFactsEnabled:CheckBox;
      private var wwiiFactsSize:DropdownMenu;
      private var wwiiFactsSizeLabel:TextField;
      private var wwiiFactsError:TextField;
      private var innerKeys:Array = [];
      private var tankmateInnerTabs:ButtonBarEx;
      private var tankmateKey:KeyInput;
      private var tankmateEnabled:CheckBox;
      private var tankmateFeatureControls:Array = [];
      private var tankmateContactsGroup:FieldSet;
      private var tankmateBattleGroup:FieldSet;
      private var tankmateBannerGroup:FieldSet;
      private var tankmateWelcome:SoundButtonEx;
      private var tankmateOnlinePreview:SoundButtonEx;
      private var tankmateOfflinePreview:SoundButtonEx;
      private var tankmatePreviousStyle:SoundButtonEx;
      private var tankmateNextStyle:SoundButtonEx;
      private var tankmateStyleName:TextField;
      private var tankmateStylePosition:TextField;
      private var tankmateSizeLabel:TextField;
      private var tankmateSize:DropdownMenu;
      private var tankmatePreviewGroup:Sprite;
      private var tankmatePreviewCaptions:Array = [];
      private var tankmatePreviewArt:Sprite;
      private var tankmatePreviewImages:Array = [];
      private var tankmatePreviewValues:Array = [];
      private var tankmateFieldSet:FieldSet;
      private var tankmateLabel:TextField;
      private var tankmateDescription:TextField;
      private var tankmateState:Object;
      private var tankmateSync:Boolean = false;
      private var tankmateCapture:Boolean = false;
      private var tankmateActive:Boolean = false;
      private var tankmateHooksReady:Boolean = false;
      private var tankmateDirty:Boolean = false;
      private var tankmateRestoreModsTab:Boolean = false;
      private static const TANKMATE_LINK:String = "tankmate.signal";
      private static const FRONTLINE_LINK:String = "frontline.settings";
      private static const WWII_FACTS_LINK:String = "battle.wwii-facts";
      // ViewStack is a small timeline placeholder, not the content rectangle.
      // These are the stock Settings tab dimensions in the bundled movie.
      private static const TANKMATE_CONTENT_WIDTH:Number = 802;
      private static const TANKMATE_CONTENT_HEIGHT:Number = 523;
      private static const PREVIEW_SIDE_INSET:Number = 46;
      private static const PREVIEW_ONLINE_WIDTH:Number = 390;
      private static const PREVIEW_OFFLINE_WIDTH:Number = 260;
      private static const PREVIEW_COLUMN_GAP:Number = 12;
      private static const PREVIEW_ART_HEIGHT:Number = 86;

      override protected function configUI() : void
      {
         super.configUI();
         tabs.addEventListener(IndexEvent.INDEX_CHANGE, this.onTankmateTab, false, 1000, true);
         addEventListener(Event.ENTER_FRAME, this.onTankmateFrame, false, 0, true);
         this.tankmateHooksReady = true;
      }

      override public function as_setData(data:Object) : void
      {
         var active:Boolean = this.tankmateActive;
         this.tankmateSync = true;
         super.as_setData(data);
         this.installTankmateTab();
         if(active)
         {
            tabs.selectedIndex = this.tankmateTabIndex();
         }
         this.tankmateSync = false;
         this.showTankmate(active);
         this.tankmateRestoreModsTab = active;
      }

      override public function as_openTab(index:Number) : void
      {
         // The native refresh follows as_setData with the last stock tab.
         // Mods lives outside the stock ViewStack and keeps its selection.
         if(this.tankmateRestoreModsTab)
         {
            this.tankmateRestoreModsTab = false;
            if(this.tankmateActive)
            {
               return;
            }
         }
         super.as_openTab(index);
      }

      public function as_setTankmateSettings(data:Object) : void
      {
         var newPanel:Boolean = this.tankmateState == null;
         this.tankmateState = data;
         this.installTankmateTab();
         this.tankmateDirty = Boolean(data.dirty);
         this.tankmateCapture = Boolean(data.capturing);
         this.syncTankmateControls();
         if(newPanel && this.tankmatePane != null)
         {
            this.refreshInnerTabs();
         }
      }

      public function as_setFrontlineSettings(data:Object) : void
      {
         var newPanel:Boolean = this.frontlineState == null;
         this.frontlineState = data;
         this.installTankmateTab();
         if(this.frontlineContent != null)
         {
            this.syncFrontlineControls();
            if(newPanel)
            {
               this.refreshInnerTabs();
            }
         }
      }

      public function as_setWwiiFactsSettings(data:Object) : void
      {
         var newPanel:Boolean = this.wwiiFactsState == null;
         this.wwiiFactsState = data;
         this.installTankmateTab();
         if(this.wwiiFactsContent != null)
         {
            this.syncWwiiFactsControls();
            if(newPanel)
            {
               this.refreshInnerTabs();
            }
         }
      }

      private function makeTankmateComponent(name:String) : Object
      {
         var componentClass:Class = getDefinitionByName(name) as Class;
         return new componentClass();
      }

      private function makeTankmateText() : TextField
      {
         var text:TextField = new TextField();
         var format:TextFormat = new TextFormat("$TextFont", 12, 0x969687);
         format.align = "left";
         format.leading = 2;
         text.defaultTextFormat = format;
         text.embedFonts = true;
         text.selectable = false;
         text.mouseEnabled = false;
         return text;
      }

      private function buildTankmatePane() : void
      {
         this.tankmatePane = new Sprite();
         this.tankmatePane.x = view.x;
         this.tankmatePane.y = view.y;
         this.tankmatePane.visible = false;
         // Native controls need a stage before validateNow initializes them.
         addChild(this.tankmatePane);
         var background:Object = this.makeTankmateComponent("Window_BGForm");
         background.width = TANKMATE_CONTENT_WIDTH;
         background.height = TANKMATE_CONTENT_HEIGHT;
         this.tankmatePane.addChild(background);
         this.tankmateFieldSet = this.makeTankmateComponent("FieldSet") as FieldSet;
         this.tankmateFieldSet.x = 2;
         this.tankmateFieldSet.y = 34;
         this.tankmateFieldSet.width = TANKMATE_CONTENT_WIDTH - 4;
         this.tankmateFieldSet.height = TANKMATE_CONTENT_HEIGHT - 36;
         this.tankmateFieldSet.showLabel = false;
         this.tankmatePane.addChild(this.tankmateFieldSet);

         this.tankmateInnerTabs = this.makeTankmateComponent("ButtonBarEx") as ButtonBarEx;
         this.tankmateInnerTabs.itemRendererName = "SmallTabButton";
         this.tankmateInnerTabs.autoSize = "right";
         this.tankmateInnerTabs.paddingHorizontal = 15;
         this.tankmateInnerTabs.x = 2;
         this.tankmateInnerTabs.y = 0;
         this.tankmateInnerTabs.width = TANKMATE_CONTENT_WIDTH - 4;
         this.tankmateInnerTabs.height = 28;
         this.tankmatePane.addChild(this.tankmateInnerTabs);
         this.tankmateInnerTabs.addEventListener(IndexEvent.INDEX_CHANGE, this.onInnerTab, false, 0, true);
         this.tankmateContent = new Sprite();
         this.tankmatePane.addChild(this.tankmateContent);
         this.tankmateContactsGroup = this.makeTankmateFieldSet(16, 86, 377, 139);
         this.tankmateBattleGroup = this.makeTankmateFieldSet(409, 86, 377, 139);
         this.tankmateBannerGroup = this.makeTankmateFieldSet(16, 241, 770, 243);
         this.tankmateSizeLabel = this.makeTankmateText();
         this.tankmateSizeLabel.y = 262;
         this.tankmateSizeLabel.height = 24;
         this.tankmateSizeLabel.visible = false;
         this.tankmateContent.addChild(this.tankmateSizeLabel);
         this.tankmateSize = this.makePanelMenu(this.tankmateContent, 259, 3);
         this.tankmateSize.width = 126;
         this.tankmateSize.visible = false;
         this.tankmateSize.addEventListener(ListEvent.INDEX_CHANGE, this.onTankmateSize, false, 0, true);

         this.tankmateLabel = this.makeTankmateText();
         this.tankmateLabel.x = 32;
         this.tankmateLabel.y = 150;
         this.tankmateLabel.width = 204;
         this.tankmateLabel.height = 28;
         this.tankmateLabel.wordWrap = true;
         this.tankmateContent.addChild(this.tankmateLabel);

         this.tankmateKey = this.makeTankmateComponent("KeyInputUI") as KeyInput;
         this.tankmateKey.x = 239;
         this.tankmateKey.y = 145;
         this.tankmateContent.addChild(this.tankmateKey);
         this.tankmateKey.addEventListener(Event.SELECT, this.onTankmateCapture, false, 0, true);
         this.tankmateKey.validateNow();
         this.tankmateKey.keys = [];

         this.tankmateEnabled = this.makeTankmateComponent("CheckBox") as CheckBox;
         this.tankmateEnabled.x = 24;
         this.tankmateEnabled.y = 48;
         this.tankmateEnabled.width = 470;
         this.tankmateContent.addChild(this.tankmateEnabled);
         this.tankmateEnabled.addEventListener(Event.SELECT, this.onTankmateEnabled, false, 0, true);

         this.tankmateDescription = this.makeTankmateText();
         this.tankmateDescription.x = 44;
         this.tankmateDescription.y = 68;
         this.tankmateDescription.width = 650;
         this.tankmateDescription.height = 27;
         this.tankmateDescription.multiline = true;
         this.tankmateDescription.wordWrap = true;
         this.tankmateContent.addChild(this.tankmateDescription);
         this.tankmateWelcome = this.makeWelcomeButton(this.tankmateContent, TANKMATE_LINK);
         this.tankmateWelcome.y = 491;
         this.tankmateStyleName = this.makeTankmateText();
         this.tankmateStyleName.x = 201;
         this.tankmateStyleName.y = 294;
         this.tankmateStyleName.width = 400;
         this.tankmateStyleName.height = 24;
         this.tankmateStyleName.defaultTextFormat = new TextFormat("$TextFont", 15, 0xE2DFCD, null, null, null, null, null, "center");
         this.tankmateContent.addChild(this.tankmateStyleName);
         this.tankmateStylePosition = this.makeTankmateText();
         this.tankmateStylePosition.x = 651;
         this.tankmateStylePosition.y = 295;
         this.tankmateStylePosition.width = 97;
         this.tankmateStylePosition.height = 24;
         this.tankmateStylePosition.defaultTextFormat = new TextFormat("$TextFont", 13, 0xBDB6A3, null, null, null, null, null, "right");
         this.tankmateContent.addChild(this.tankmateStylePosition);
         this.buildTankmatePreview();
         this.tankmatePreviousStyle = this.makeStyleArrow(160, -1);
         this.tankmateNextStyle = this.makeStyleArrow(610, 1);
         this.tankmateOnlinePreview = this.makePanelButton(this.tankmateContent,
            this.tankmatePreviewGroup.x + this.tankmatePreviewCaptions[0].x, 446);
         this.tankmateOfflinePreview = this.makePanelButton(this.tankmateContent,
            this.tankmatePreviewGroup.x + this.tankmatePreviewCaptions[1].x, 446);
         this.tankmateOnlinePreview.addEventListener(ButtonEvent.CLICK, this.onTankmatePreview, false, 0, true);
         this.tankmateOfflinePreview.addEventListener(ButtonEvent.CLICK, this.onTankmatePreview, false, 0, true);
         this.buildTankmateFeatures();
         this.buildFrontlinePane();
         this.buildWwiiFactsPane();
         this.refreshInnerTabs();
         this.syncTankmateControls();
      }

      private function makeTankmateFieldSet(x:Number, y:Number, width:Number, height:Number) : FieldSet
      {
         var group:FieldSet = this.makeTankmateComponent("FieldSet") as FieldSet;
         group.x = x;
         group.y = y;
         group.mouseEnabled = group.mouseChildren = false;
         this.tankmateContent.addChild(group);
         group.validateNow();
         group.setSize(width, height);
         // The stock FieldSet draws its border from the scale-nine background.
         group.bg.width = width;
         group.bg.height = height;
         group.invalidate();
         return group;
      }

      private function buildTankmateFeatures() : void
      {
         for(var index:int = 0; index < 4; ++index)
         {
            var group:FieldSet = index == 0 ? this.tankmateContactsGroup : this.tankmateBattleGroup;
            var row:int = index == 0 ? 0 : index - 1;
            var box:CheckBox = this.makeTankmateComponent("CheckBox") as CheckBox;
            box.x = group.x + 16;
            box.y = group.y + 24 + row * 32;
            box.width = 345;
            box.visible = false;
            box.addEventListener(Event.SELECT, this.onTankmateFeature, false, 0, true);
            this.tankmateContent.addChild(box);
            this.tankmateFeatureControls.push(box);
         }
      }

      private function onTankmateFeature(event:Event) : void
      {
         var box:CheckBox = event.currentTarget as CheckBox;
         var index:int = this.tankmateFeatureControls.indexOf(box);
         if(!this.tankmateSync && box.visible && index >= 0)
         {
            var option:Object = this.tankmateState.featureOptions[index];
            onSettingsChangeS(this.settingsLink(this.tankmateState, TANKMATE_LINK),
               {action:"feature", key:option.key, value:Boolean(box.selected)});
         }
      }

      private function buildTankmatePreview() : void
      {
         var group:Sprite = new Sprite();
         group.x = 24;
         group.y = 325;
         group.mouseEnabled = false;
         group.mouseChildren = false;
         group.visible = false;
         this.tankmatePreviewGroup = group;
         this.tankmateContent.addChild(group);

         for(var index:int = 0; index < 2; index++)
         {
            var caption:TextField = this.makeTankmateText();
            caption.x = index == 0 ? PREVIEW_SIDE_INSET : PREVIEW_SIDE_INSET + PREVIEW_ONLINE_WIDTH + PREVIEW_COLUMN_GAP;
            caption.y = 0;
            caption.width = index == 0 ? PREVIEW_ONLINE_WIDTH : PREVIEW_OFFLINE_WIDTH;
            caption.height = 23;
            group.addChild(caption);
            this.tankmatePreviewCaptions.push(caption);
         }
         this.tankmatePreviewArt = new Sprite();
         this.tankmatePreviewArt.y = 23;
         group.addChild(this.tankmatePreviewArt);
      }

      private function syncTankmatePreview(data:Object) : void
      {
         var samples:Array = data.bannerPreviews as Array;
         var visible:Boolean = samples != null && samples.length == 2;
         this.tankmatePreviewGroup.visible = visible;
         if(!visible)
         {
            this.clearTankmatePreview();
            return;
         }

         this.tankmatePreviewCaptions[0].text = data.bannerOnlineLabel;
         this.tankmatePreviewCaptions[1].text = data.bannerOfflineLabel;
         var values:Array = [];
         for each(var sample:Object in samples)
         {
            values.push(sample.width, sample.height, sample.images.length, sample.labels.length);
            for each(var image:Object in sample.images)
            {
               values.push(image.path, image.x, image.y, image.width, image.height, image.color);
            }
            for each(var label:Object in sample.labels)
            {
               values.push(label.text, label.clan, label.x, label.y, label.width, label.height,
                  label.color, label.size, label.align, label.bold, label.bannerFont, label.aspect, label.clanBold, label.clanSize);
            }
         }
         if(this.matchesTankmatePreview(values))
         {
            return;
         }

         this.clearTankmatePreview();
         this.tankmatePreviewValues = values;
         var scale:Number = Math.min(PREVIEW_ONLINE_WIDTH / samples[0].width,
            PREVIEW_OFFLINE_WIDTH / samples[1].width,
            PREVIEW_ART_HEIGHT / Math.max(samples[0].height, samples[1].height));
         this.drawTankmatePreview(samples[0], this.tankmatePreviewCaptions[0].x, scale);
         this.drawTankmatePreview(samples[1], this.tankmatePreviewCaptions[1].x, scale);
         this.centerTankmatePreviewButton(this.tankmateOnlinePreview, 0, samples[0].width * scale);
         this.centerTankmatePreviewButton(this.tankmateOfflinePreview, 1, samples[1].width * scale);
      }

      private function centerTankmatePreviewButton(button:SoundButtonEx, column:int, width:Number) : void
      {
         button.validateNow();
         var bounds:Rectangle = button.getBounds(this.tankmateContent);
         var center:Number = this.tankmatePreviewGroup.x + this.tankmatePreviewCaptions[column].x + width / 2;
         button.x += Math.round(center - (bounds.x + bounds.width / 2));
      }

      private function matchesTankmatePreview(values:Array) : Boolean
      {
         if(values.length != this.tankmatePreviewValues.length)
         {
            return false;
         }
         for(var index:int = 0; index < values.length; index++)
         {
            if(values[index] !== this.tankmatePreviewValues[index])
            {
               return false;
            }
         }
         return true;
      }

      private function drawTankmatePreview(sample:Object, left:Number, scale:Number) : void
      {
         var artwork:Sprite = new Sprite();
         artwork.x = left;
         artwork.scaleX = artwork.scaleY = scale;
         this.tankmatePreviewArt.addChild(artwork);
         for each(var layer:Object in sample.images)
         {
            var image:Image = new Image();
            image.x = layer.x;
            image.y = layer.y;
            image.smoothing = true;
            if(layer.hasOwnProperty("color"))
            {
               var tint:ColorTransform = new ColorTransform();
               tint.color = uint(layer.color);
               image.transform.colorTransform = tint;
            }
            this.tankmatePreviewImages.push({image:image, width:layer.width, height:layer.height});
            image.addEventListener(Event.CHANGE, this.onTankmatePreviewImage, false, 0, true);
            artwork.addChild(image);
            image.source = "img://" + layer.path;
            if(image.ready)
            {
               image.width = layer.width;
               image.height = layer.height;
            }
         }
         for each(var label:Object in sample.labels)
         {
            if(!label.text && !label.clan)
            {
               continue;
            }
            var field:TextField = this.makeTankmateText();
            var bannerFont:String = label.bannerFont as String;
            var aspect:Number = bannerFont ? label.aspect : 1;
            field.embedFonts = !bannerFont;
            var format:TextFormat = new TextFormat(bannerFont ? bannerFont : "$TextFont", label.size, label.color, label.bold);
            format.align = label.align;
            field.defaultTextFormat = format;
            // TextField adds a two-pixel gutter before left-aligned text.
            field.x = label.x - (label.align == "left" ? 2 * aspect : 0);
            field.y = label.y;
            field.width = label.width / aspect;
            field.height = label.height;
            field.scaleX = aspect;
            var text:String = label.text;
            var clan:String = label.clan;
            field.text = clan ? text + " " + clan : text;
            var clanFormat:TextFormat = null;
            if(clan)
            {
               clanFormat = new TextFormat();
               clanFormat.color = bannerFont ? 0xA29B8C : 0xB2AA98;
               if(bannerFont)
               {
                  clanFormat.bold = label.clanBold;
                  clanFormat.size = label.clanSize;
               }
               field.setTextFormat(clanFormat, text.length + 1, field.length);
            }
            // TextField reserves a two-pixel gutter on each side.
            var fit:Number = Math.min(1, (label.width / aspect - 4) / field.textWidth,
               (field.height - 4) / field.textHeight);
            if(fit < 1)
            {
               format.size = Math.max(1, Math.floor(label.size * fit));
               field.setTextFormat(format);
               if(clanFormat)
               {
                  if(bannerFont)
                  {
                     clanFormat.size = Math.max(1, Math.floor(label.clanSize * fit));
                  }
                  field.setTextFormat(clanFormat, text.length + 1, field.length);
               }
            }
            field.y += Math.max(0, Math.floor((field.height - field.textHeight - 4) / 2));
            artwork.addChild(field);
         }
      }

      private function onTankmatePreviewImage(event:Event) : void
      {
         var image:Image = event.currentTarget as Image;
         for each(var item:Object in this.tankmatePreviewImages)
         {
            if(item.image == image && image.ready)
            {
               image.width = item.width;
               image.height = item.height;
               return;
            }
         }
      }

      private function clearTankmatePreview() : void
      {
         for each(var item:Object in this.tankmatePreviewImages)
         {
            item.image.removeEventListener(Event.CHANGE, this.onTankmatePreviewImage);
            item.image.dispose();
         }
         this.tankmatePreviewImages = [];
         this.tankmatePreviewValues = [];
         while(this.tankmatePreviewArt.numChildren > 0)
         {
            this.tankmatePreviewArt.removeChildAt(this.tankmatePreviewArt.numChildren - 1);
         }
      }

      private function buildFrontlinePane() : void
      {
         this.frontlineContent = new Sprite();
         this.tankmatePane.addChild(this.frontlineContent);
         this.frontlineEnabled = this.makeTankmateComponent("CheckBox") as CheckBox;
         this.frontlineEnabled.x = 24;
         this.frontlineEnabled.y = 62;
         this.frontlineEnabled.width = 550;
         this.frontlineContent.addChild(this.frontlineEnabled);
         this.frontlineEnabled.addEventListener(Event.SELECT, this.onFrontlineEnabled, false, 0, true);
         this.frontlineDistanceLabel = this.frontlineLabel(113);
         this.frontlineStyleLabel = this.frontlineLabel(161);
         this.frontlineDistance = this.makePanelMenu(this.frontlineContent, 110, 3);
         this.frontlineStyle = this.makePanelMenu(this.frontlineContent, 158, 2);
         this.frontlineDistance.addEventListener(ListEvent.INDEX_CHANGE, this.onFrontlineChoice, false, 0, true);
         this.frontlineStyle.addEventListener(ListEvent.INDEX_CHANGE, this.onFrontlineChoice, false, 0, true);
         this.frontlineError = this.frontlineLabel(206);
         this.frontlineError.visible = false;
         this.frontlineWelcome = this.makeWelcomeButton(this.frontlineContent, FRONTLINE_LINK);
         this.frontlineWelcome.y = 246;
         this.syncFrontlineControls();
      }

      private function makeWelcomeButton(parent:Sprite, link:String) : SoundButtonEx
      {
         var button:SoundButtonEx = this.makePanelButton(parent, 24, 218);
         button.data = link;
         button.addEventListener(ButtonEvent.CLICK, this.onWelcomeClick, false, 0, true);
         return button;
      }

      private function makeStyleArrow(left:Number, direction:int) : SoundButtonEx
      {
         var holder:Sprite = new Sprite();
         holder.x = left;
         holder.y = 292;
         // ButtonBlack uses a fixed-width timeline skin. Scale the holder to keep its hit area inside the gutter.
         holder.scaleX = 0.2;
         this.tankmateContent.addChild(holder);
         var button:SoundButtonEx = this.makePanelButton(holder, 0, 0);
         button.label = "";
         button.visible = true;
         button.addEventListener(ButtonEvent.CLICK, this.onTankmateStyle, false, 0, true);
         var arrow:Sprite = new Sprite();
         arrow.mouseEnabled = false;
         arrow.x = 80;
         arrow.y = 11;
         arrow.scaleX = direction / holder.scaleX;
         arrow.graphics.lineStyle(2, 0xD4CBB7, 1, true);
         arrow.graphics.moveTo(-2, -4);
         arrow.graphics.lineTo(2, 0);
         arrow.graphics.lineTo(-2, 4);
         holder.addChild(arrow);
         holder.visible = false;
         return button;
      }

      private function makePanelButton(parent:Sprite, left:Number, top:Number) : SoundButtonEx
      {
         var button:SoundButtonEx = this.makeTankmateComponent(Linkages.BUTTON_BLACK) as SoundButtonEx;
         button.x = left;
         button.y = top;
         button.setSize(230, 28);
         button.useHtmlText = true;
         button.visible = false;
         parent.addChild(button);
         return button;
      }

      private function buildWwiiFactsPane() : void
      {
         this.wwiiFactsContent = new Sprite();
         this.tankmatePane.addChild(this.wwiiFactsContent);
         this.wwiiFactsEnabled = this.makeTankmateComponent("CheckBox") as CheckBox;
         this.wwiiFactsEnabled.x = 24;
         this.wwiiFactsEnabled.y = 62;
         this.wwiiFactsEnabled.width = 550;
         this.wwiiFactsContent.addChild(this.wwiiFactsEnabled);
         this.wwiiFactsEnabled.addEventListener(Event.SELECT, this.onWwiiFactsEnabled, false, 0, true);
         this.wwiiFactsSizeLabel = this.makeTankmateText();
         this.wwiiFactsSizeLabel.x = 24;
         this.wwiiFactsSizeLabel.y = 113;
         this.wwiiFactsSizeLabel.width = 350;
         this.wwiiFactsSizeLabel.height = 28;
         this.wwiiFactsContent.addChild(this.wwiiFactsSizeLabel);
         this.wwiiFactsSize = this.makePanelMenu(this.wwiiFactsContent, 110, 3);
         this.wwiiFactsSize.addEventListener(ListEvent.INDEX_CHANGE, this.onWwiiFactsSize, false, 0, true);
         this.wwiiFactsError = this.makeTankmateText();
         this.wwiiFactsError.x = 24;
         this.wwiiFactsError.y = 160;
         this.wwiiFactsError.width = 550;
         this.wwiiFactsError.height = 28;
         this.wwiiFactsError.visible = false;
         this.wwiiFactsContent.addChild(this.wwiiFactsError);
         this.wwiiFactsWelcome = this.makeWelcomeButton(this.wwiiFactsContent, WWII_FACTS_LINK);
         this.syncWwiiFactsControls();
      }

      private function syncWwiiFactsControls() : void
      {
         var data:Object = this.wwiiFactsState;
         if(data != null)
         {
            this.tankmateSync = true;
            this.wwiiFactsEnabled.label = data.enabledLabel;
            this.wwiiFactsEnabled.selected = Boolean(data.enabled);
            this.wwiiFactsSizeLabel.text = data.sizeLabel;
            if(this.wwiiFactsSize.dataProvider.length == 0)
            {
               this.wwiiFactsSize.dataProvider = this.panelChoices(data.sizeLabels);
            }
            this.wwiiFactsSize.selectedIndex = int(data.size);
            this.wwiiFactsError.text = data.saveErrorLabel;
            this.wwiiFactsError.visible = Boolean(data.error);
            this.setPanelButtonLabel(this.wwiiFactsWelcome, data.welcomeLabel);
            this.tankmateSync = false;
         }
      }

      private function onWwiiFactsEnabled(event:Event) : void
      {
         if(!this.tankmateSync && this.wwiiFactsState != null)
         {
            onSettingsChangeS(WWII_FACTS_LINK, {action:"enabled", value:Boolean(this.wwiiFactsEnabled.selected)});
         }
      }

      private function onWwiiFactsSize(event:ListEvent) : void
      {
         if(!this.tankmateSync && this.wwiiFactsState != null && event.index >= 0)
         {
            onSettingsChangeS(WWII_FACTS_LINK, {action:"size", index:event.index});
         }
      }

      private function setPanelButtonLabel(button:SoundButtonEx, label:String) : void
      {
         button.visible = label != null && label.length > 0;
         if(button.visible)
         {
            var escaped:String = label.split("&").join("&amp;").split("<").join("&lt;").split(">").join("&gt;");
            button.label = '<font size="16">' + escaped + '</font>';
         }
      }

      private function onWelcomeClick(event:ButtonEvent) : void
      {
         var button:SoundButtonEx = event.currentTarget as SoundButtonEx;
         onSettingsChangeS(String(button.data), {action:"show_welcome"});
      }

      private function settingsLink(data:Object, fallback:String) : String
      {
         return data != null && data.settingsLink ? String(data.settingsLink) : fallback;
      }

      private function syncFrontlineControls() : void
      {
         var data:Object = this.frontlineState;
         if(data == null)
         {
            return;
         }
         this.tankmateSync = true;
         this.frontlineEnabled.visible = Boolean(data.enabledLabel);
         if(this.frontlineEnabled.visible)
         {
            this.frontlineEnabled.label = data.enabledLabel;
            this.frontlineEnabled.selected = Boolean(data.enabled);
         }
         this.frontlineWelcome.data = this.settingsLink(data, FRONTLINE_LINK);
         this.frontlineDistanceLabel.text = data.checkDistanceLabel;
         this.frontlineStyleLabel.text = data.lineStyleLabel;
         this.frontlineError.text = data.saveErrorLabel;
         this.frontlineError.visible = Boolean(data.error);
         this.setPanelButtonLabel(this.frontlineWelcome, data.welcomeLabel);
         if(this.frontlineDistance.dataProvider.length == 0)
         {
            this.frontlineDistance.dataProvider = this.panelChoices(data.distanceLabels);
            this.frontlineStyle.dataProvider = this.panelChoices(data.styleLabels);
         }
         this.frontlineDistance.selectedIndex = int(data.distance);
         this.frontlineStyle.selectedIndex = int(data.style);
         this.tankmateSync = false;
      }

      private function panelChoices(labels:Array) : DataProvider
      {
         var rows:Array = [];
         for each(var label:String in labels)
         {
            rows.push({label:label});
         }
         return new DataProvider(rows);
      }

      private function frontlineLabel(top:Number) : TextField
      {
         var label:TextField = this.makeTankmateText();
         label.x = 24;
         label.y = top;
         label.width = 350;
         label.height = 28;
         this.frontlineContent.addChild(label);
         return label;
      }

      private function makePanelMenu(parent:Sprite, top:Number, rowCount:int) : DropdownMenu
      {
         var dropdown:DropdownMenu = this.makeTankmateComponent("DropdownMenuUI") as DropdownMenu;
         dropdown.dropdown = "DropdownMenu_ScrollingList";
         dropdown.itemRenderer = "DropDownListItemRendererSound";
         dropdown.x = 414;
         dropdown.y = top;
         dropdown.width = 156;
         dropdown.rowCount = rowCount;
         dropdown.dataProvider = new DataProvider([]);
         parent.addChild(dropdown);
         return dropdown;
      }

      private function onFrontlineEnabled(event:Event) : void
      {
         if(!this.tankmateSync && this.frontlineEnabled.visible)
         {
            onSettingsChangeS(this.settingsLink(this.frontlineState, FRONTLINE_LINK),
               {action:"enabled", value:Boolean(this.frontlineEnabled.selected)});
         }
      }

      private function onFrontlineChoice(event:ListEvent) : void
      {
         if(!this.tankmateSync && this.frontlineState != null && event.index >= 0)
         {
            onSettingsChangeS(this.settingsLink(this.frontlineState, FRONTLINE_LINK), {
               action:event.currentTarget == this.frontlineDistance ? "distance" : "style", index:event.index});
         }
      }

      private function refreshInnerTabs() : void
      {
         var selected:String = this.innerKeys[this.tankmateInnerTabs.selectedIndex];
         var rows:Array = [];
         this.innerKeys = [];
         if(this.tankmateState != null)
         {
            this.innerKeys.push("tankmate");
            rows.push({label:"Tankmate Signal"});
         }
         if(this.frontlineState != null)
         {
            this.innerKeys.push("frontline");
            rows.push({label:"Frontline"});
         }
         if(this.wwiiFactsState != null)
         {
            this.innerKeys.push("wwiiFacts");
            rows.push({label:"WWII Facts"});
         }
         this.tankmateInnerTabs.dataProvider = new DataProvider(rows);
         this.tankmateInnerTabs.selectedIndex = Math.max(0, this.innerKeys.indexOf(selected));
         this.onInnerTab(null);
      }

      private function onInnerTab(event:Event) : void
      {
         var selected:String = this.innerKeys[this.tankmateInnerTabs.selectedIndex];
         this.tankmateContent.visible = selected == "tankmate";
         this.tankmateFieldSet.visible = !this.tankmateContent.visible;
         this.frontlineContent.visible = selected == "frontline";
         this.wwiiFactsContent.visible = selected == "wwiiFacts";
         if(!this.tankmateContent.visible && this.tankmateSize.isOpen())
         {
            this.tankmateSize.close();
         }
         if(!this.tankmateContent.visible && this.tankmateCapture)
         {
            this.tankmateCapture = false;
            onSettingsChangeS(this.settingsLink(this.tankmateState, TANKMATE_LINK), {action:"cancel_capture"});
         }
      }

      private function tankmateTabIndex() : int
      {
         if(tabs.dataProvider == null)
         {
            return -1;
         }
         for(var i:int = 0; i < tabs.dataProvider.length; i++)
         {
            if(tabs.dataProvider[i].alias == "tankmateMods")
            {
               return i;
            }
         }
         return -1;
      }

      private function installTankmateTab() : void
      {
         if(tabs.dataProvider == null || (this.tankmateState == null && this.frontlineState == null && this.wwiiFactsState == null))
         {
            return;
         }
         var labelState:Object = this.tankmateState != null ? this.tankmateState :
            (this.frontlineState != null ? this.frontlineState : this.wwiiFactsState);
         var label:String = labelState.modsLabel;
         var index:int = this.tankmateTabIndex();
         if(index == -1)
         {
            tabs.dataProvider.push(new TabsDataVo({label:label, linkage:"tankmateMods", alias:"tankmateMods"}));
            tabs.dataProvider.invalidate();
         }
         else if(tabs.dataProvider[index].label != label)
         {
            tabs.dataProvider[index].label = label;
            tabs.dataProvider.invalidate();
         }
      }

      private function onTankmateTab(event:Event) : void
      {
         var index:int = this.tankmateTabIndex();
         if(this.tankmateSync || (index >= 0 && tabs.selectedIndex == index))
         {
            event.stopImmediatePropagation();
            if(!this.tankmateSync)
            {
               this.showTankmate(true);
            }
            return;
         }
         this.showTankmate(false);
      }

      private function showTankmate(active:Boolean) : void
      {
         this.tankmateActive = active;
         if(active && this.tankmatePane == null && this.tankmateHooksReady)
         {
            this.buildTankmatePane();
         }
         if(this.tankmatePane != null)
         {
            if(!active && this.tankmateSize.isOpen())
            {
               this.tankmateSize.close();
            }
            this.tankmatePane.visible = active;
         }
         view.visible = !active;
         if(!active && this.tankmateCapture)
         {
            this.tankmateCapture = false;
            onSettingsChangeS(this.settingsLink(this.tankmateState, TANKMATE_LINK), {action:"cancel_capture"});
         }
      }

      private function syncTankmateControls() : void
      {
         if(this.tankmatePane == null || this.tankmateState == null)
         {
            return;
         }
         this.tankmateSync = true;
         var data:Object = this.tankmateState;
         var hasEnabled:Boolean = Boolean(data.enabledLabel);
         this.tankmateLabel.text = data.hotkeyLabel;
         this.tankmateEnabled.label = hasEnabled ? data.enabledLabel : data.devLabel;
         this.tankmateEnabled.selected = hasEnabled ? Boolean(data.enabled) : Boolean(data.dev_mode);
         var options:Array = data.featureOptions as Array;
         var hasFeatures:Boolean = options != null && options.length == this.tankmateFeatureControls.length;
         this.tankmateContactsGroup.showLabel = Boolean(data.contactsHeading);
         this.tankmateBattleGroup.showLabel = Boolean(data.battleHeading);
         this.tankmateContactsGroup.label = data.contactsHeading || "";
         this.tankmateBattleGroup.label = data.battleHeading || "";
         this.tankmateBattleGroup.visible = hasFeatures;
         for(var index:int = 0; index < this.tankmateFeatureControls.length; ++index)
         {
            var box:CheckBox = this.tankmateFeatureControls[index];
            box.visible = hasFeatures;
            if(hasFeatures)
            {
               box.label = options[index].label;
               box.selected = Boolean(options[index].value);
            }
         }
         this.tankmateDescription.visible = !hasEnabled;
         if(!hasEnabled)
         {
            this.tankmateDescription.text = data.devDescription;
         }
         this.setPanelButtonLabel(this.tankmateOnlinePreview, data.onlinePreviewLabel);
         this.setPanelButtonLabel(this.tankmateOfflinePreview, data.offlinePreviewLabel);
         var sizes:Array = data.bannerSizeLabels as Array;
         this.tankmateSizeLabel.visible = this.tankmateSize.visible = sizes != null && sizes.length > 0;
         if(this.tankmateSize.visible)
         {
            this.tankmateSizeLabel.text = data.bannerSizeLabel;
            var sizeLabelWidth:Number = Math.ceil(this.tankmateSizeLabel.textWidth) + 4;
            this.tankmateSizeLabel.width = sizeLabelWidth;
            this.tankmateSizeLabel.x = Math.round((TANKMATE_CONTENT_WIDTH - sizeLabelWidth
               - 12 - this.tankmateSize.width) / 2);
            this.tankmateSize.x = this.tankmateSizeLabel.x + sizeLabelWidth + 12;
            if(this.tankmateSize.dataProvider.length == 0)
            {
               this.tankmateSize.dataProvider = this.panelChoices(sizes);
            }
            this.tankmateSize.selectedIndex = int(data.bannerSize);
         }
         var styles:Array = data.bannerStyleLabels as Array;
         var hasStyle:Boolean = styles != null && styles.length > 0;
         this.tankmateBannerGroup.showLabel = hasStyle;
         this.tankmateStyleName.visible = this.tankmateStylePosition.visible = hasStyle;
         if(hasStyle)
         {
            var styleIndex:int = int(data.bannerStyle);
            this.tankmateBannerGroup.label = data.bannerStyleLabel;
            this.tankmateStyleName.text = styles[styleIndex];
            this.tankmateStylePosition.text = (styleIndex + 1) + " / " + styles.length;
         }
         this.syncTankmatePreview(data);
         var canCycle:Boolean = hasStyle && styles.length > 1;
         this.tankmatePreviousStyle.parent.visible = this.tankmateNextStyle.parent.visible = canCycle;
         this.tankmateWelcome.data = this.settingsLink(data, TANKMATE_LINK);
         this.setPanelButtonLabel(this.tankmateWelcome, data.welcomeLabel);
         this.tankmateKey.selected = this.tankmateCapture;
         this.tankmateKey.label = this.tankmateState.shortcutLabel;
         this.tankmateKey.validateNow();
         this.tankmateKey.textField.text = this.tankmateState.shortcutLabel;
         this.tankmateKey.alert.visible = false;
         this.tankmateSync = false;
      }

      private function onTankmateCapture(event:Event) : void
      {
         if(!this.tankmateSync)
         {
            this.tankmateCapture = Boolean(this.tankmateKey.selected);
            onSettingsChangeS(this.settingsLink(this.tankmateState, TANKMATE_LINK), {action:this.tankmateCapture ? "capture" : "cancel_capture"});
         }
      }

      private function onTankmateEnabled(event:Event) : void
      {
         if(!this.tankmateSync)
         {
            onSettingsChangeS(this.settingsLink(this.tankmateState, TANKMATE_LINK),
               {action:this.tankmateState.enabledLabel ? "enabled" : "dev_mode", value:Boolean(this.tankmateEnabled.selected)});
         }
      }

      private function onTankmatePreview(event:ButtonEvent) : void
      {
         onSettingsChangeS(this.settingsLink(this.tankmateState, TANKMATE_LINK),
            {action:"preview_banner", online:event.currentTarget == this.tankmateOnlinePreview});
      }

      private function onTankmateSize(event:ListEvent) : void
      {
         if(!this.tankmateSync && this.tankmateActive && this.tankmateContent.visible
            && this.tankmateSize.visible && event.index >= 0)
         {
            onSettingsChangeS(this.settingsLink(this.tankmateState, TANKMATE_LINK),
               {action:"banner_size", index:event.index});
         }
      }

      private function onTankmateStyle(event:ButtonEvent) : void
      {
         if(!this.tankmateSync && this.tankmateActive && this.tankmateContent.visible
            && this.tankmateStyleName.visible)
         {
            var count:int = this.tankmateState.bannerStyleLabels.length;
            var step:int = event.currentTarget == this.tankmatePreviousStyle ? -1 : 1;
            var index:int = (int(this.tankmateState.bannerStyle) + count + step) % count;
            onSettingsChangeS(this.settingsLink(this.tankmateState, TANKMATE_LINK),
               {action:"banner_style", index:index});
         }
      }

      private function onTankmateFrame(event:Event) : void
      {
         this.installTankmateTab();
         if(this.tankmateActive)
         {
            view.visible = false;
         }
         if(this.tankmateDirty || (this.frontlineState != null && Boolean(this.frontlineState.dirty))
            || (this.wwiiFactsState != null && Boolean(this.wwiiFactsState.dirty)))
         {
            applyBtn.enabled = true;
         }
         if(this.tankmatePane != null && this.tankmateState != null)
         {
            this.tankmateKey.textField.text = this.tankmateState.shortcutLabel;
            this.tankmateKey.alert.visible = false;
         }
      }

      override protected function onDispose() : void
      {
         removeEventListener(Event.ENTER_FRAME, this.onTankmateFrame);
         tabs.removeEventListener(IndexEvent.INDEX_CHANGE, this.onTankmateTab);
         if(this.tankmatePane != null)
         {
            this.clearTankmatePreview();
            this.tankmateKey.removeEventListener(Event.SELECT, this.onTankmateCapture);
            this.tankmateEnabled.removeEventListener(Event.SELECT, this.onTankmateEnabled);
            this.tankmateKey.dispose();
            this.tankmateEnabled.dispose();
            this.tankmateContactsGroup.dispose();
            this.tankmateBattleGroup.dispose();
            this.tankmateBannerGroup.dispose();
            this.tankmateSize.removeEventListener(ListEvent.INDEX_CHANGE, this.onTankmateSize);
            if(this.tankmateSize.isOpen())
            {
               this.tankmateSize.close();
            }
            this.tankmateSize.dispose();
            for each(var box:CheckBox in this.tankmateFeatureControls)
            {
               box.removeEventListener(Event.SELECT, this.onTankmateFeature);
               box.dispose();
            }
            this.tankmateFeatureControls = [];
            this.frontlineEnabled.removeEventListener(Event.SELECT, this.onFrontlineEnabled);
            this.frontlineEnabled.dispose();
            this.tankmateOnlinePreview.removeEventListener(ButtonEvent.CLICK, this.onTankmatePreview);
            this.tankmateOfflinePreview.removeEventListener(ButtonEvent.CLICK, this.onTankmatePreview);
            this.tankmateOnlinePreview.dispose();
            this.tankmateOfflinePreview.dispose();
            this.tankmatePreviousStyle.removeEventListener(ButtonEvent.CLICK, this.onTankmateStyle);
            this.tankmateNextStyle.removeEventListener(ButtonEvent.CLICK, this.onTankmateStyle);
            this.tankmatePreviousStyle.dispose();
            this.tankmateNextStyle.dispose();
            this.wwiiFactsEnabled.removeEventListener(Event.SELECT, this.onWwiiFactsEnabled);
            this.wwiiFactsEnabled.dispose();
            this.wwiiFactsSize.removeEventListener(ListEvent.INDEX_CHANGE, this.onWwiiFactsSize);
            this.wwiiFactsSize.dispose();
            this.tankmateWelcome.removeEventListener(ButtonEvent.CLICK, this.onWelcomeClick);
            this.frontlineWelcome.removeEventListener(ButtonEvent.CLICK, this.onWelcomeClick);
            this.wwiiFactsWelcome.removeEventListener(ButtonEvent.CLICK, this.onWelcomeClick);
            this.tankmateWelcome.dispose();
            this.frontlineWelcome.dispose();
            this.wwiiFactsWelcome.dispose();
            this.frontlineDistance.removeEventListener(ListEvent.INDEX_CHANGE, this.onFrontlineChoice);
            this.frontlineStyle.removeEventListener(ListEvent.INDEX_CHANGE, this.onFrontlineChoice);
            this.frontlineDistance.dispose();
            this.frontlineStyle.dispose();
            this.tankmateInnerTabs.removeEventListener(IndexEvent.INDEX_CHANGE, this.onInnerTab);
            this.tankmateInnerTabs.dispose();
            this.tankmateFieldSet.dispose();
            removeChild(this.tankmatePane);
            this.tankmatePane = null;
         }
         super.onDispose();
      }
