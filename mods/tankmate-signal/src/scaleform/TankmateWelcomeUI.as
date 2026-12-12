      // Injected into the stock dialog; the builder gives its root a unique name.
      private static const CONTENT_WIDTH:Number = 720;
      private static const CONTENT_HEIGHT:Number = 400;
      private static const DESIGN_WIDTH:Number = 1760;
      private static const BUTTON_WIDTH:Number = 160;
      private static const BUTTON_HEIGHT:Number = 32;
      private static const VIEWPORT_MARGIN:Number = 24;
      private var fitScale:Number = 1;
      private var welcomeContent:Sprite;
      private var welcomePages:Array;
      private var welcomePageContent:Sprite;
      private var welcomePageNumber:TextField;
      private var welcomeBackCaption:TextField;
      private var welcomePage:int = 0;
      private var welcomeNextLabel:String;
      private var welcomeFinishLabel:String;
      private var welcomeImages:Array = [];
      private var welcomeInput:Object;
      private var escapeDown:Boolean = false;
      private static const FRONTLINE_MAP_SIZE:Number = 700;

      override public function get width() : Number
      {
         return Math.floor(CONTENT_WIDTH * fitScale);
      }

      override protected function getBackgroundActualHeight() : Number
      {
         return 336 * fitScale;
      }

      override public function get height() : Number
      {
         return Math.floor(CONTENT_HEIGHT * fitScale);
      }

      override public function as_setTitle(value:String) : void
      {
         super.as_setTitle("");
      }

      override public function updateStage(stageWidth:Number, stageHeight:Number) : void
      {
         if(window != null && stageWidth > 0 && stageHeight > 0)
         {
            var availableWidth:Number = stageWidth - App.utils.viewRestrictions.horizontalOffset
                                        - window.contentPadding.horizontal - VIEWPORT_MARGIN;
            var availableHeight:Number = stageHeight - App.utils.viewRestrictions.verticalOffset
                                         - window.contentPadding.vertical - VIEWPORT_MARGIN;
            var nextScale:Number = Math.min(1, availableWidth / CONTENT_WIDTH,
                                             availableHeight / CONTENT_HEIGHT);
            if(nextScale > 0 && nextScale != fitScale)
            {
               fitScale = nextScale;
               if(welcomeContent != null)
               {
                  welcomeContent.scaleX = welcomeContent.scaleY = width / DESIGN_WIDTH;
               }
               invalidateLayout();
            }
         }
         super.updateStage(stageWidth, stageHeight);
      }

      override protected function applyLayout() : void
      {
         textField.visible = false;
         super.applyLayout();
      }

      override protected function layoutButtons(backgroundHeight:Number) : void
      {
         var buttonWidth:Number = Math.round(BUTTON_WIDTH * fitScale);
         var buttonHeight:Number = Math.round(BUTTON_HEIGHT * fitScale);
         var footerY:Number = Math.round(backgroundHeight);
         thirdBtn.setSize(buttonWidth, buttonHeight);
         thirdBtn.y = footerY;
         if(this.welcomePages == null)
         {
            thirdBtn.x = Math.round((width - buttonWidth) / 2);
         }
         else
         {
            var inset:Number = Math.round(VIEWPORT_MARGIN * fitScale);
            firstBtn.setSize(buttonWidth, buttonHeight);
            firstBtn.x = inset;
            firstBtn.y = footerY;
            firstBtn.validateNow();
            this.welcomeBackCaption.width = buttonWidth;
            this.welcomeBackCaption.height = buttonHeight;
            this.welcomeBackCaption.x = firstBtn.x;
            this.welcomeBackCaption.y = footerY + Math.round(7 * fitScale);
            this.welcomeBackCaption.setTextFormat(new TextFormat(null, Math.max(9, Math.round(13 * fitScale))));
            thirdBtn.x = width - inset - buttonWidth;
         }
         thirdBtn.validateNow();
      }

      override protected function onBtnClick(data:Object) : void
      {
         if(this.welcomePages != null && data != null)
         {
            if(data.id == "tankmateBack")
            {
               this.showWelcomePage(0);
               setFocus(thirdBtn);
               return;
            }
            if(data.id == SimpleDialog.SUBMIT_BUTTON && this.welcomePage == 0)
            {
               this.showWelcomePage(1);
               return;
            }
         }
         super.onBtnClick(data);
      }

      private function welcomeText(value:String, xPos:Number, yPos:Number, wide:Number,
                                   high:Number, size:Number = 34, title:Boolean = false) : TextField
      {
         var field:TextField = new TextField();
         var format:TextFormat = new TextFormat(title ? "$TitleFont" : "$TextFont", size,
                                               title ? 0xF0E2C0 : 0xD2C3A1);
         format.align = "left";
         format.leading = 4;
         field.defaultTextFormat = format;
         field.embedFonts = true;
         field.selectable = false;
         field.mouseEnabled = false;
         field.multiline = true;
         field.wordWrap = true;
         field.x = xPos;
         field.y = yPos;
         field.width = wide;
         field.height = high;
         field.text = value;
         (this.welcomePageContent == null ? this.welcomeContent : this.welcomePageContent).addChild(field);
         return field;
      }

      private function welcomeImage(path:String, xPos:Number, yPos:Number,
                                    wide:Number, high:Number) : Image
      {
         var image:Image = new Image();
         image.x = xPos;
         image.y = yPos;
         image.mouseEnabled = false;
         image.mouseChildren = false;
         image.smoothing = true;
         this.welcomeImages.push({image:image, wide:wide, high:high});
         image.addEventListener(Event.CHANGE, this.onWelcomeImage, false, 0, true);
         (this.welcomePageContent == null ? this.welcomeContent : this.welcomePageContent).addChild(image);
         image.source = "img://" + path;
         if(image.ready)
         {
            image.width = wide;
            image.height = high;
         }
         return image;
      }

      private function onWelcomeImage(event:Event) : void
      {
         for each(var item:Object in this.welcomeImages)
         {
            if(item.image == event.currentTarget && item.image.ready)
            {
               item.image.width = item.wide;
               item.image.height = item.high;
            }
         }
      }

      public function as_setTankmateWelcome(data:Object) : void
      {
         if(this.welcomeContent != null)
         {
            return;
         }
         this.welcomeContent = new Sprite();
         var inputClass:Class = getDefinitionByName("scaleform.clik.managers.InputDelegate") as Class;
         this.welcomeInput = inputClass["getInstance"]();
         this.welcomeInput.addEventListener(InputEvent.INPUT, this.onWelcomeInput, false, 1000, true);
         this.welcomeContent.scaleX = this.welcomeContent.scaleY = width / DESIGN_WIDTH;
         this.configureWelcomeButton(thirdBtn);
         thirdBtn.label = data.gotIt;
         thirdBtn.bgMc.transform.colorTransform = new ColorTransform(1.05, 0.72, 0.4, 1, 18, 2, 0);
         this.welcomeContent.mouseEnabled = false;
         this.welcomeContent.mouseChildren = false;
         addChild(this.welcomeContent);
         this.welcomeContent.graphics.beginFill(0, 0);
         this.welcomeContent.graphics.drawRect(0, 0, DESIGN_WIDTH, 820);
         this.welcomeContent.graphics.endFill();
         if(data.factSample != null)
         {
            this.buildFactPreview(data);
            invalidateLayout();
            updateStage(App.appWidth, App.appHeight);
            return;
         }
         if(data.mapImage != null)
         {
            this.buildFrontlinePreview(data);
            invalidateLayout();
            updateStage(App.appWidth, App.appHeight);
            return;
         }
         this.buildWelcomePages(data);
         invalidateLayout();
         updateStage(App.appWidth, App.appHeight);
      }

      private function configureWelcomeButton(button:SoundButtonEx) : void
      {
         button.dynamicSizeByText = false;
         button.autoSize = "none";
         button.textField.autoSize = "center";
         button.usePreventUpdateTextScale = true;
      }

      private function buildWelcomePages(data:Object) : void
      {
         var graphics:Graphics = this.welcomeContent.graphics;
         graphics.beginFill(0x666342, 0.16);
         graphics.drawRect(0, 0, DESIGN_WIDTH, 145);
         graphics.endFill();
         graphics.lineStyle(1, 0xC7B78E, 0.6);
         graphics.moveTo(48, 145);
         graphics.lineTo(1712, 145);
         graphics.moveTo(48, 786);
         graphics.lineTo(1712, 786);

         this.welcomeText(data.title, 72, 30, 1616, 90, 62, true);
         this.welcomeText(String(data.settings).split("\n").join(" "), 74, 718, 1600, 62, 33);
         this.welcomePageNumber = this.centeredWelcomeText("1 / 2", 760, 834, 240, 56, 38);

         this.welcomePages = [new Sprite(), new Sprite()];
         this.welcomeContent.addChild(this.welcomePages[0]);
         this.welcomeContent.addChild(this.welcomePages[1]);
         this.welcomePageContent = this.welcomePages[0];
         this.buildContactPage(data);
         this.welcomePageContent = this.welcomePages[1];
         this.buildBattlePage(data);
         this.welcomePageContent = null;

         this.configureWelcomeButton(firstBtn);
         firstBtn.label = "";
         firstBtn.data = {id:"tankmateBack"};
         firstBtn.visible = true;
         this.welcomeBackCaption = new TextField();
         this.welcomeBackCaption.defaultTextFormat = new TextFormat("$TitleFont", 13, 0xD2C3A1,
                                                                  null, null, null, null, null, "center");
         this.welcomeBackCaption.embedFonts = true;
         this.welcomeBackCaption.mouseEnabled = false;
         this.welcomeBackCaption.selectable = false;
         this.welcomeBackCaption.text = data.backLabel;
         addChild(this.welcomeBackCaption);
         this.welcomeNextLabel = data.nextLabel;
         this.welcomeFinishLabel = data.gotIt;
         this.showWelcomePage(0);
      }

      private function centeredWelcomeText(value:String, xPos:Number, yPos:Number, wide:Number,
                                           high:Number, size:Number, title:Boolean = false) : TextField
      {
         var field:TextField = this.welcomeText(value, xPos, yPos, wide, high, size, title);
         var format:TextFormat = field.defaultTextFormat;
         format.align = "center";
         field.defaultTextFormat = format;
         field.setTextFormat(format);
         return field;
      }

      private function showWelcomePage(page:int) : void
      {
         this.welcomePage = page;
         this.welcomePages[0].visible = page == 0;
         this.welcomePages[1].visible = page == 1;
         this.welcomePageNumber.text = String(page + 1) + " / 2";
         firstBtn.enabled = page != 0;
         this.welcomeBackCaption.textColor = page == 0 ? 0x85816E : 0xE2D6BA;
         thirdBtn.label = page == 0 ? this.welcomeNextLabel : this.welcomeFinishLabel;
      }

      private function buildContactPage(data:Object) : void
      {
         this.welcomeText(data.contactsTitle, 72, 168, 1616, 84, 66, true);
         this.drawWelcomeExampleFrame();
         this.drawWelcomeBanner(data.contactBanner);
         this.drawWelcomeList([data.alerts, data.message, data.battle]);
      }

      private function drawWelcomeBanner(sample:Object) : void
      {
         var page:Sprite = this.welcomePageContent;
         var banner:Sprite = new Sprite();
         var scale:Number = Math.min(1100 / sample.width, 160 / sample.height);
         banner.scaleX = banner.scaleY = scale;
         banner.x = (DESIGN_WIDTH - sample.width * scale) / 2;
         banner.y = 264 + (200 - sample.height * scale) / 2;
         page.addChild(banner);
         this.welcomePageContent = banner;
         for each(var layer:Object in sample.images)
         {
            this.welcomeImage(layer.path, layer.x, layer.y, layer.width, layer.height);
         }
         for each(var label:Object in sample.labels)
         {
            if(!label.text)
            {
               continue;
            }
            var field:TextField = new TextField();
            var format:TextFormat = new TextFormat(label.bannerFont, label.size, label.color, label.bold);
            format.align = label.align;
            field.defaultTextFormat = format;
            field.mouseEnabled = field.selectable = false;
            field.x = label.x - (label.align == "left" ? 2 * label.aspect : 0);
            field.y = label.y;
            field.width = label.width / label.aspect;
            field.height = label.height;
            field.scaleX = label.aspect;
            field.text = label.text;
            var fit:Number = Math.min(1, (field.width - 4) / field.textWidth,
               (field.height - 4) / field.textHeight);
            if(fit < 1)
            {
               format.size = Math.max(1, Math.floor(label.size * fit));
               field.setTextFormat(format);
            }
            field.y += Math.max(0, Math.floor((field.height - field.textHeight - 4) / 2));
            banner.addChild(field);
         }
         this.welcomePageContent = page;
      }

      private function buildBattlePage(data:Object) : void
      {
         this.welcomeText(data.friendsTitle, 72, 168, 1616, 84, 66, true);
         this.drawWelcomeExampleFrame();
         this.drawWelcomeRoster(94, data.allyLabel, false, 0x42E8D0,
            [["Boreal_4", "IS-7"], ["IronFox_7", "Badger"], ["Northwind", "STB-1"]]);
         this.drawWelcomeRoster(1250, data.enemyLabel, true, 0xFF69AB,
            [["Oakridge", "Maus"], ["SilverPine", "Leopard 1"], ["Granite_9", "T110E4"]]);
         this.drawWelcomeBattleNotice(data.friendsTitle);
         var nextY:Number = this.drawWelcomeList(data.battleDetails);
         this.welcomeText(data.friends, 75, nextY + 5, 1595, 70, 29);
      }

      private function drawWelcomeRoster(xPos:Number, title:String, enemy:Boolean, friendColor:uint,
                                         rows:Array) : void
      {
         var graphics:Graphics = this.welcomePageContent.graphics;
         var teamColor:uint = enemy ? 0xA1483D : 0x64853C;
         graphics.lineStyle();
         graphics.beginFill(teamColor, 0.34);
         graphics.drawRect(xPos, 279, 416, 40);
         graphics.endFill();
         this.centeredWelcomeText(title, xPos, 284, 416, 33, 27, true);
         for(var index:int = 0; index < rows.length; ++index)
         {
            var yPos:Number = 323 + index * 40;
            var color:uint = index == 1 ? friendColor : 0xD6CEB7;
            graphics.beginFill(index == 1 ? friendColor : teamColor, index == 1 ? 0.20 : 0.16);
            graphics.drawRect(xPos, yPos, 416, 37);
            graphics.endFill();
            graphics.beginFill(index == 1 ? friendColor : teamColor);
            graphics.drawRect(enemy ? xPos + 411 : xPos, yPos, 5, 37);
            graphics.endFill();
            var name:TextField = this.welcomeText(rows[index][0], xPos + (enemy ? 165 : 18),
                                                 yPos + 3, 235, 34, 26, index == 1);
            name.textColor = color;
            var vehicle:TextField = this.welcomeText(rows[index][1], xPos + (enemy ? 18 : 258),
                                                    yPos + 3, 145, 34, 24);
            vehicle.textColor = color;
         }
      }

      private function drawWelcomeBattleNotice(title:String) : void
      {
         var art:Graphics = this.welcomePageContent.graphics;
         this.centeredWelcomeText("0 : 0", 760, 277, 240, 40, 31, true);
         this.centeredWelcomeText("00:26", 610, 314, 540, 56, 50, true);
         art.lineStyle();
         art.beginFill(0x78934A);
         art.drawRect(639, 292, 116, 5);
         art.endFill();
         art.beginFill(0xA65447);
         art.drawRect(1005, 292, 116, 5);
         art.endFill();
         art.beginFill(0x1E2018, 0.94);
         art.moveTo(642, 407);
         art.lineTo(668, 377);
         art.lineTo(1092, 377);
         art.lineTo(1118, 407);
         art.lineTo(1092, 437);
         art.lineTo(668, 437);
         art.lineTo(642, 407);
         art.endFill();
         art.beginFill(0xB99D65, 0.85);
         art.drawRect(676, 377, 408, 2);
         art.drawRect(550, 406, 82, 2);
         art.drawRect(1128, 406, 82, 2);
         art.endFill();
         var caption:TextField = this.centeredWelcomeText(title, 725, 388, 355, 41, 32, true);
         caption.multiline = false;
         caption.wordWrap = false;
         if(caption.textWidth > caption.width - 4)
         {
            caption.setTextFormat(new TextFormat(null, 32 * (caption.width - 4) / caption.textWidth));
         }
         art.beginFill(0xBDAD87);
         art.drawCircle(708, 399, 5);
         art.drawRoundRect(701, 405, 15, 11, 6);
         art.endFill();
         art.beginFill(0xE2D2A9);
         art.drawCircle(694, 397, 6);
         art.drawRoundRect(684, 404, 19, 14, 8);
         art.endFill();
      }

      private function drawWelcomeExampleFrame() : void
      {
         var graphics:Graphics = this.welcomePageContent.graphics;
         graphics.lineStyle(2, 0x6C6550, 0.9);
         graphics.beginFill(0x24271F);
         graphics.drawRect(72, 264, 1616, 200);
         graphics.endFill();
      }

      private function drawWelcomeList(lines:Array) : Number
      {
         var yPos:Number = 489;
         var graphics:Graphics = this.welcomePageContent.graphics;
         graphics.lineStyle();
         for each(var value:String in lines)
         {
            graphics.beginFill(0xB49B68);
            graphics.drawRect(76, yPos + 13, 11, 11);
            graphics.endFill();
            var line:TextField = this.welcomeText(value, 102, yPos, 1580, 60, 33);
            line.autoSize = "left";
            yPos += line.height + 7;
         }
         return yPos;
      }

      override protected function onDispose() : void
      {
         if(this.welcomeInput != null)
         {
            this.welcomeInput.removeEventListener(InputEvent.INPUT, this.onWelcomeInput);
            this.welcomeInput = null;
         }
         for each(var item:Object in this.welcomeImages)
         {
            item.image.removeEventListener(Event.CHANGE, this.onWelcomeImage);
            item.image.dispose();
         }
         this.welcomeImages = [];
         if(this.welcomeBackCaption != null)
         {
            removeChild(this.welcomeBackCaption);
            this.welcomeBackCaption = null;
         }
         if(this.welcomeContent != null)
         {
            removeChild(this.welcomeContent);
            this.welcomeContent = null;
         }
         super.onDispose();
      }

      private function onWelcomeInput(event:InputEvent) : void
      {
         if(window == null || event.details.code != Keyboard.ESCAPE ||
               (!this.escapeDown && !canCloseFromInputDetails(event.details)))
         {
            return;
         }
         event.handled = true;
         event.preventDefault();
         event.stopImmediatePropagation();
         if(event.details.value == InputValue.KEY_DOWN)
         {
            this.escapeDown = true;
         }
         else if(event.details.value == InputValue.KEY_UP)
         {
            this.escapeDown = false;
            if(onTryClosingS())
            {
               onWindowCloseS();
            }
         }
      }

      private function buildFactPreview(data:Object) : void
      {
         this.welcomeContent.graphics.beginFill(0x666342, 0.16);
         this.welcomeContent.graphics.drawRect(0, 0, DESIGN_WIDTH, 290);
         this.welcomeContent.graphics.endFill();
         this.welcomeContent.graphics.lineStyle(1, 0xC7B78E, 0.6);
         this.welcomeContent.graphics.moveTo(48, 290);
         this.welcomeContent.graphics.lineTo(1712, 290);

         this.welcomeText(data.title, 72, 48, 1616, 112, 88, true);
         this.welcomeText(data.intro, 76, 158, 1608, 118, 39);
         this.welcomeText(data.details, 76, 344, 1608, 150, 40);
         if(String(data.factSample).length > 0)
         {
            this.welcomeText(data.sampleLabel, 76, 530, 1608, 70, 42, true);
            this.welcomeImage("gui/maps/icons/wwii-facts/card-shade.png", 60, 586, 1640, 179);
            var sample:TextField = this.welcomeText(data.factSample, 112, 612, 1536, 145, 40);
            var format:TextFormat = sample.defaultTextFormat;
            format.align = "center";
            sample.setTextFormat(format);
         }
      }

      private function buildFrontlinePreview(data:Object) : void
      {
         var mapX:Number = 72;
         var mapY:Number = 56;
         var size:Number = FRONTLINE_MAP_SIZE;
         this.welcomeContent.graphics.beginFill(0x282820);
         this.welcomeContent.graphics.drawRect(mapX, mapY, size, size);
         this.welcomeContent.graphics.endFill();
         this.welcomeImage(data.mapImage, mapX, mapY, size, size);

         this.welcomeText(data.title, 840, 66, 848, 110, 88, true);
         var intro:TextField = this.welcomeText(data.intro, 844, 194, 844, 120, 42);
         intro.autoSize = "left";
         var body:TextField = this.welcomeText(data.description.join("\n\n"),
                                              844, intro.y + intro.height + 20, 844, 150, 39);
         body.autoSize = "left";
         if(data.legend != null)
         {
            var rowY:Number = body.y + body.height + 24;
            var dashLengths:Array = [94, 15, 5, 15];
            for(var i:int = 0; i < data.legend.length; ++i)
            {
               var label:TextField = this.welcomeText(data.legend[i], 962, rowY, 726, 62, 35);
               label.autoSize = "left";
               var sampleY:Number = rowY + 23;
               var faint:Boolean = i >= 2;
               this.drawLegendSample(sampleY, dashLengths[i], faint ? 9 : 13, 0x21251E, faint ? 0.42 : 0.95);
               this.drawLegendSample(sampleY, dashLengths[i], faint ? 4 : 7, 0xFFEDBC, faint ? 0.42 : 0.95);
               rowY += Math.max(50, label.height + 9);
            }
         }
      }

      private function drawLegendSample(yPos:Number, dashLength:Number, weight:Number,
                                        color:uint, opacity:Number) : void
      {
         var graphics:Graphics = this.welcomeContent.graphics;
         graphics.lineStyle(weight, color, opacity, false, "normal", "none");
         for(var offset:Number = 0; offset < 94; offset += dashLength + 10)
         {
            graphics.moveTo(848 + offset, yPos);
            graphics.lineTo(848 + Math.min(94, offset + dashLength), yPos);
         }
      }
