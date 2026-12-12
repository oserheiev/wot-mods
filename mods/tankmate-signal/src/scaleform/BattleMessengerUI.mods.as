      private var tankmateTabs:Sprite;
      private var tankmateMenu:Sprite;
      private var tankmateHistory:Sprite;
      private var tankmateStockFeed:Sprite;
      private var tankmateStockBackground:Sprite;
      private var tankmateRows:Vector.<BattleMessage> = new Vector.<BattleMessage>();
      private var tankmateLines:Array = [];
      private var tankmateHistoryEnd:int;
      private var tankmateHistoryStart:int;
      private var tankmateSearch:TextField;
      private var tankmateSearchHint:TextField;
      private var tankmateResults:Sprite;
      private var tankmateStatus:TextField;
      private var tankmateContacts:Array;
      private var tankmateConversations:Array = [];
      private var tankmateSelected:String = "";
      private var tankmateMainDraft:String = "";
      private var tankmateStockReceivers:Array = [];
      private var tankmateStockIndex:int;
      private var tankmateReceivers:Vector.<BattleMessengerReceiverVO>;
      private var tankmateEnabled:Boolean;
      private var tankmateOffset:int;
      private var tankmatePendingState:Object;
      private var tankmateLabels:Object;
      private var tankmateOwnName:String;
      private var tankmateAvailableWidth:int = 218;
      private var tankmatePickerOwnsFocus:Boolean;
      private static const TANKMATE_INK:uint = 0x151510;
      private static const TANKMATE_EDGE:uint = 0x514b3c;
      private static const TANKMATE_TEXT:uint = 0xe9e2d0;
      private static const TANKMATE_MUTED:uint = 0xb5ad96;
      private static const TANKMATE_ACCENT:uint = 0xd4aa65;
      private static const TANKMATE_ROW:int = 22;
      private static const TANKMATE_MENU_HEIGHT:int = 168;
      private static const TANKMATE_HISTORY_HEIGHT:int = 132;

      override protected function configUI() : void
      {
         super.configUI();
         this.tankmateTabs = new Sprite();
         this.tankmateMenu = new Sprite();
         this.tankmateHistory = new Sprite();
         this.tankmateHistory.mouseChildren = false;
         this.tankmateStatus = this.tankmateText(202,18,0xf1af87);
         this.tankmateHistory.visible = this.tankmateTabs.visible = this.tankmateMenu.visible = false;
         addChild(this.tankmateHistory);
         addChild(this.tankmateTabs);
         addChild(this.tankmateStatus);
         addChild(this.tankmateMenu);
         addEventListener(FocusRequestEvent.REQUEST_FOCUS,this.tankmateSyncTabAlpha);
         addEventListener(REMOVE_FOCUS,this.tankmateSyncTabAlpha);
         this.messageInputField.addEventListener(Event.CHANGE,this.tankmateSaveDraft);
         this.tankmateHistory.addEventListener(MouseEvent.MOUSE_WHEEL,this.tankmateScrollHistory);
         if(this.tankmatePendingState != null)
         {
            this.as_setTankmateConversations(this.tankmatePendingState);
            this.tankmatePendingState = null;
         }
      }

      private var tankmateFriendNotice:Sprite;
      private var tankmateFriendNoticeText:TextField;
      private var tankmateMinimapTints:Dictionary = new Dictionary(true);
      private var tankmateNoticeY:Number = 204;

      private function tankmateBattlePage() : BaseBattlePage
      {
         var node:DisplayObject = parent;
         while(node != null)
         {
            if(node is BaseBattlePage)
            {
               return node as BaseBattlePage;
            }
            node = node.parent;
         }
         return null;
      }

      public function as_updateTankmateFriendNotice(message:String) : Boolean
      {
         var page:BaseBattlePage = this.tankmateBattlePage();
         if(message == "" || page == null || page.stage == null || !page.visible)
         {
            if(this.tankmateFriendNotice != null)
            {
               this.tankmateFriendNotice.visible = false;
            }
            return false;
         }
         if(this.tankmateFriendNotice == null)
         {
            this.tankmateFriendNotice = new Sprite();
            this.tankmateFriendNotice.mouseEnabled = this.tankmateFriendNotice.mouseChildren = false;
            this.tankmateFriendNoticeText = this.tankmateText(350,22,TANKMATE_TEXT);
            var noticeFormat:TextFormat = this.tankmateFriendNoticeText.defaultTextFormat;
            noticeFormat.size = 15;
            this.tankmateFriendNoticeText.defaultTextFormat = noticeFormat;
            this.tankmateFriendNoticeText.autoSize = "left";
            this.tankmateFriendNotice.addChild(this.tankmateFriendNoticeText);
            page.addChild(this.tankmateFriendNotice);
         }
         if(this.tankmateFriendNoticeText.text != message)
         {
            this.drawTankmateFriendNotice(message);
         }
         var timer:DisplayObject = page.prebattleTimer as DisplayObject;
         if(timer != null && timer.visible)
         {
            this.tankmateNoticeY = Math.max(204,Math.min(250,timer.getBounds(page).bottom + 8));
         }
         var mid:Point = page.globalToLocal(new Point(page.stage.stageWidth / 2,0));
         this.tankmateFriendNotice.x = Math.round(mid.x - this.tankmateFriendNotice.width / 2);
         this.tankmateFriendNotice.y = Math.round(this.tankmateNoticeY);
         this.tankmateFriendNotice.visible = true;
         return true;
      }

      private function drawTankmateFriendNotice(message:String) : void
      {
         var caption:TextField = this.tankmateFriendNoticeText;
         caption.text = message;

         var wingWidth:int = 82;
         var gap:int = 7;
         var corner:int = 12;
         var height:int = 32;
         var middle:int = height / 2;
         var left:int = wingWidth + gap;
         var iconWidth:int = 21;
         var iconGap:int = 9;
         var contentWidth:Number = iconWidth + iconGap + caption.width;
         var width:Number = Math.max(150,contentWidth + 2 * (corner + 6));
         var right:Number = left + width;
         var contentX:Number = left + Math.round((width - contentWidth) / 2);
         caption.x = contentX + iconWidth + iconGap;
         caption.y = Math.round((height - caption.height) / 2);

         var art:Graphics = this.tankmateFriendNotice.graphics;
         art.clear();
         art.beginFill(0x1E2018,0.94);
         art.moveTo(left,middle);
         art.lineTo(left + corner,0);
         art.lineTo(right - corner,0);
         art.lineTo(right,middle);
         art.lineTo(right - corner,height);
         art.lineTo(left + corner,height);
         art.lineTo(left,middle);
         art.endFill();

         art.beginFill(0xB99D65,0.9);
         art.drawRect(left + corner + 3,0,width - 2 * (corner + 3),1);
         art.endFill();

         var gradient:Matrix = new Matrix();
         gradient.createGradientBox(wingWidth,1,0,0,middle);
         art.beginGradientFill(GradientType.LINEAR,[0xD5C399,0xD5C399],[0,0.85],[0,255],gradient);
         art.drawRect(0,middle,wingWidth,1);
         art.endFill();
         gradient.createGradientBox(wingWidth,1,0,right + gap,middle);
         art.beginGradientFill(GradientType.LINEAR,[0xD5C399,0xD5C399],[0.85,0],[0,255],gradient);
         art.drawRect(right + gap,middle,wingWidth,1);
         art.endFill();

         art.beginFill(0xBDAD87);
         art.drawCircle(contentX + 15,11,3);
         art.moveTo(contentX + 10,20);
         art.curveTo(contentX + 10,14,contentX + 15,14);
         art.curveTo(contentX + 20,14,contentX + 20,20);
         art.lineTo(contentX + 20,22);
         art.lineTo(contentX + 10,22);
         art.lineTo(contentX + 10,20);
         art.endFill();

         art.beginFill(0xE2D2A9);
         art.drawCircle(contentX + 6,10,3.5);
         art.moveTo(contentX,21);
         art.curveTo(contentX,14,contentX + 6,14);
         art.curveTo(contentX + 12,14,contentX + 12,21);
         art.lineTo(contentX + 12,24);
         art.lineTo(contentX,24);
         art.lineTo(contentX,21);
         art.endFill();
      }

      public function as_tintTankmateMinimap(colors:Object) : void
      {
         var page:BaseBattlePage = this.tankmateBattlePage();
         var previous:Dictionary = this.tankmateMinimapTints;
         this.tankmateMinimapTints = new Dictionary(true);
         if(colors != null && page != null && page.minimap != null)
         {
            this.tankmateTintMinimapNodes(page.minimap,colors,previous);
         }
         for(var icon:Object in previous)
         {
            icon.filters = previous[icon];
         }
      }

      private function tankmateTintMinimapNodes(root:DisplayObjectContainer, colors:Object, previous:Dictionary) : void
      {
         for(var index:int = 0; index < root.numChildren; ++index)
         {
            var node:DisplayObject = root.getChildAt(index);
            var entry:VehicleMinimapEntry = node as VehicleMinimapEntry;
            if(entry != null && colors.hasOwnProperty(entry.vehicleID.toString()))
            {
               var rgb:uint = uint(colors[entry.vehicleID]);
               var icons:Array = [entry.allyGreenAnimation,entry.enemyRedAnimation,entry.enemyPurpleAnimation,
                  entry.teamKillerBlueAnimation,entry.hpCircle];
               var tint:ColorMatrixFilter = this.tankmateMinimapFilter(rgb);
               for each(var icon:DisplayObject in icons)
               {
                  if(icon != null)
                  {
                     var original:Array = previous[icon] as Array;
                     if(original == null)
                     {
                        original = icon.filters;
                     }
                     delete previous[icon];
                     this.tankmateMinimapTints[icon] = original;
                     icon.filters = original.concat([tint]);
                  }
               }
            }
            else if(entry == null && node is DisplayObjectContainer)
            {
               this.tankmateTintMinimapNodes(node as DisplayObjectContainer,colors,previous);
            }
         }
      }

      private function tankmateMinimapFilter(rgb:uint) : ColorMatrixFilter
      {
         var red:Number = ((rgb >> 16) & 255) / 255;
         var green:Number = ((rgb >> 8) & 255) / 255;
         var blue:Number = (rgb & 255) / 255;
         // Keep the native icon's dark edging and alpha. Read brightness from
         // the dominant channel of the stock ally or enemy asset.
         return green > red
            ? new ColorMatrixFilter([0,red,0,0,0, 0,green,0,0,0, 0,blue,0,0,0, 0,0,0,1,0])
            : new ColorMatrixFilter([red,0,0,0,0, green,0,0,0,0, blue,0,0,0,0, 0,0,0,1,0]);
      }

      override protected function onDispose() : void
      {
         this.as_tintTankmateMinimap(null);
         if(this.tankmateFriendNotice != null && this.tankmateFriendNotice.parent != null)
         {
            this.tankmateFriendNotice.parent.removeChild(this.tankmateFriendNotice);
         }
         if(this.tankmateTabs != null)
         {
            removeEventListener(FocusRequestEvent.REQUEST_FOCUS,this.tankmateSyncTabAlpha);
            removeEventListener(REMOVE_FOCUS,this.tankmateSyncTabAlpha);
            this.messageInputField.removeEventListener(Event.CHANGE,this.tankmateSaveDraft);
            this.tankmateHistory.removeEventListener(MouseEvent.MOUSE_WHEEL,this.tankmateScrollHistory);
            this.tankmateCloseMenu(false);
            this.tankmateClear(this.tankmateTabs);
            this.tankmateClearHistory();
            removeChild(this.tankmateHistory);
            removeChild(this.tankmateTabs);
            removeChild(this.tankmateStatus);
            removeChild(this.tankmateMenu);
            this.tankmateTabs = null;
         }
         super.onDispose();
      }

      override protected function setupList(settings:BattleMessengerSettingsVO) : void
      {
         super.setupList(settings);
         this.tankmateSyncTabAlpha();
      }

      private function tankmateSyncTabAlpha(event:Event = null) : void
      {
         if(this.tankmateTabs != null)
         {
            this.tankmateTabs.alpha = this.tankmateMenu.visible ? 1 : this.itemBackground.alpha;
         }
      }

      override protected function setReceiver(value:BattleMessengerReceiverVO, reset:Boolean) : void
      {
         if(reset)
         {
            this.tankmateStockReceivers = [];
         }
         this.tankmateStockReceivers.push(this.tankmateCopyReceiver(value));
         if(!this.tankmateEnabled)
         {
            super.setReceiver(value,reset);
         }
         else if(this.tankmateSelected == "")
         {
            this.tankmateApplyReceivers();
         }
      }

      override protected function setReceivers(values:Vector.<BattleMessengerReceiverVO>) : void
      {
         this.tankmateStockReceivers = [];
         for each(var value:BattleMessengerReceiverVO in values)
         {
            this.tankmateStockReceivers.push(this.tankmateCopyReceiver(value));
         }
         if(!this.tankmateEnabled)
         {
            super.setReceivers(values);
         }
         else if(this.tankmateSelected == "")
         {
            this.tankmateApplyReceivers();
         }
      }

      private function tankmateCopyReceiver(value:BattleMessengerReceiverVO) : Object
      {
         return {clientId:value.clientId,labelStr:value.labelStr,orderIndex:value.orderIndex,
                 isByDefault:value.isByDefault,inputColor:value.inputColor,isEnabled:value.isEnabled};
      }

      private function tankmateApplyReceivers() : void
      {
         var previous:Vector.<BattleMessengerReceiverVO> = this.tankmateReceivers;
         var receivers:Array = this.tankmateStockReceivers;
         if(this.tankmateSelected != "")
         {
            var label:String = this.tankmateLabels.to + this.tankmateName(this.tankmateSelected);
            receivers = [{clientId:0,labelStr:'<font color="#e3ba78">' + this.tankmateEscape(label + " ") + "</font>",
                          orderIndex:0,isByDefault:true,inputColor:0xf1ead9,isEnabled:true}];
         }
         this.tankmateReceivers = new Vector.<BattleMessengerReceiverVO>();
         for each(var data:Object in receivers)
         {
            this.tankmateReceivers.push(new BattleMessengerReceiverVO(data));
         }
         super.setReceivers(this.tankmateReceivers);
         if(this.tankmateSelected == "")
         {
            super.as_changeReceiver(this.tankmateStockIndex);
         }
         if(previous != null)
         {
            for each(var expired:BattleMessengerReceiverVO in previous)
            {
               expired.dispose();
            }
         }
      }

      override public function as_changeReceiver(index:int) : void
      {
         this.tankmateStockIndex = index;
         if(this.tankmateSelected == "")
         {
            super.as_changeReceiver(index);
         }
      }

      override public function setAvailableWidthForMessages(width:int) : void
      {
         super.setAvailableWidthForMessages(width);
         this.tankmateAvailableWidth = Math.min(360,Math.max(218,width));
         if(this.tankmateEnabled && this.tankmateTabs != null)
         {
            this.tankmateLayout();
            this.tankmateDrawTabs();
         }
      }

      override public function as_enterPressed(index:int) : void
      {
         if(this.tankmateMenu != null && this.tankmateMenu.visible)
         {
            return;
         }
         if(this.tankmateSelected == "")
         {
            super.as_enterPressed(index);
            return;
         }
         if(this.isEnterButtonPressed && this.messageInputField.length > 0)
         {
            if(!super.sendMessageToChannelS(-105,this.tankmateSelected + "\n" + this.messageInputField.text))
            {
               this.tankmateStatus.text = this.tankmateLabels.retry;
               return;
            }
            this.tankmateStatus.text = "";
            this.messageInputField.text = "";
         }
         super.as_enterPressed(0);
         if(this.isEnterButtonPressed)
         {
            this.setInputVisible(true);
            this.tankmateUpdateHistoryButtons();
         }
      }

      override public function sendMessageToChannelS(index:int, message:String) : Boolean
      {
         if(this.tankmateSelected != "")
         {
            return super.sendMessageToChannelS(-105,this.tankmateSelected + "\n" + message);
         }
         return super.sendMessageToChannelS(index,message);
      }

      override public function as_unSetFocus() : void
      {
         this.tankmateCloseMenu(false);
         if(this.tankmateSelected != "")
         {
            this.tankmateSaveDraft(null);
            var text:String = this.messageInputField.text;
            super.as_unSetFocus();
            this.messageInputField.text = text;
            return;
         }
         super.as_unSetFocus();
      }

      override public function as_toggleCtrlPressFlag(pressed:Boolean) : void
      {
         if(this.tankmateSearch == null)
         {
            super.as_toggleCtrlPressFlag(pressed);
            this.tankmateSyncTabAlpha();
            if(pressed && this.tankmateSelected != "")
            {
               this.tankmateUpdateHistoryButtons();
            }
         }
      }

      override public function getComponentForFocus() : InteractiveObject
      {
         return this.tankmateSearch != null ? this.tankmateSearch : super.getComponentForFocus();
      }

      public function as_focusTankmateConversation() : void
      {
         this.tankmateCloseMenu();
         this.tankmateStatus.text = "";
         if(!this.isEnterButtonPressed)
         {
            this.as_toggleCtrlPressFlag(false);
            super.as_enterPressed(0);
         }
         this.setInputVisible(true);
         this.tankmateUpdateHistoryButtons();
         if(stage != null && this.messageInputField.selectable)
         {
            stage.focus = this.messageInputField;
            this.messageInputField.setSelection(this.messageInputField.length,this.messageInputField.length);
         }
      }

      public function as_showTankmatePmUnavailable() : void
      {
         this.tankmateStatus.text = this.tankmateLabels.unavailable;
      }

      public function as_setTankmateConversations(state:Object) : void
      {
         if(this.tankmateTabs == null)
         {
            this.tankmatePendingState = state;
            return;
         }
         this.tankmateEnabled = true;
         if(this.tankmateStockFeed == null)
         {
            this.tankmateStockFeed = this.tankmateWrapFeed(getChildByName("_messagesContainer"));
            this.tankmateStockBackground = this.tankmateWrapFeed(this.backgroundLayer);
         }
         this.tankmateLabels = state.labels;
         this.tankmateOwnName = state.ownName;
         var selected:String = state.selected;
         var changed:Boolean = this.tankmateSelected != selected;
         this.tankmateConversations = state.tabs;
         if(changed)
         {
            if(this.tankmateSelected == "")
            {
               this.tankmateMainDraft = this.messageInputField.text;
            }
            this.tankmateSelected = selected;
            this.tankmateStatus.text = "";
            this.tankmateApplyReceivers();
            if(selected == "" && !this.tankmateStockReceivers.some(function(receiver:Object,...rest):Boolean
               { return receiver.isEnabled; }))
            {
               super.as_unSetFocus();
            }
            this.messageInputField.text = selected == "" ? this.tankmateMainDraft : state.draft;
         }
         this.tankmateStockFeed.visible = this.tankmateStockBackground.visible = selected == "";
         this.tankmateHistory.visible = selected != "";
         if(changed || this.tankmateHistoryEnd == this.tankmateLines.length)
         {
            this.tankmateHistoryEnd = state.lines.length;
         }
         this.tankmateLines = state.lines;
         this.tankmateLayout();
         this.tankmateDrawTabs();
      }

      public function as_disableTankmateConversations() : void
      {
         this.tankmatePendingState = null;
         if(!this.tankmateEnabled)
         {
            return;
         }
         this.tankmateCloseMenu(false);
         this.tankmateSaveDraft(null);
         if(this.tankmateSelected != "")
         {
            this.tankmateSelected = "";
            this.tankmateApplyReceivers();
            this.messageInputField.text = this.tankmateMainDraft;
         }
         this.tankmateEnabled = false;
         this.tankmateUnwrapFeed(this.tankmateStockFeed);
         this.tankmateUnwrapFeed(this.tankmateStockBackground);
         this.tankmateStockFeed = this.tankmateStockBackground = null;
         this.tankmateTabs.visible = this.tankmateHistory.visible = false;
         this.tankmateClear(this.tankmateTabs);
         this.tankmateClearHistory();
         this.tankmateConversations = [];
         this.tankmateLines = [];
         this.tankmateHistoryStart = this.tankmateHistoryEnd = this.tankmateOffset = 0;
         this.tankmateStatus.text = "";
      }

      private function tankmateUnwrapFeed(wrapper:Sprite) : void
      {
         if(wrapper != null && wrapper.parent == this)
         {
            if(wrapper.numChildren > 0)
            {
               addChildAt(wrapper.getChildAt(0),getChildIndex(wrapper));
            }
            removeChild(wrapper);
         }
      }

      private function tankmateWrapFeed(layer:DisplayObject) : Sprite
      {
         var wrapper:Sprite = new Sprite();
         wrapper.mouseEnabled = false;
         wrapper.y = -TANKMATE_ROW - 1;
         if(layer != null)
         {
            addChildAt(wrapper,getChildIndex(layer));
            wrapper.addChild(layer);
         }
         return wrapper;
      }

      public function as_openTankmatePicker(contacts:Array) : void
      {
         this.tankmateShowMenu(contacts,true);
      }

      private function tankmateLayout() : void
      {
         this.tankmateTabs.x = this.itemBackground.x;
         this.tankmateTabs.y = this.itemBackground.y - TANKMATE_ROW - 1;
         this.tankmateHistory.x = this.tankmateTabs.x;
         this.tankmateHistory.y = this.tankmateTabs.y - TANKMATE_HISTORY_HEIGHT;
         this.tankmateStatus.x = this.tankmateTabs.x + 6;
         this.tankmateStatus.y = this.tankmateHistory.y - 18;
         this.tankmateMenu.x = this.tankmateTabs.x;
         this.tankmateMenu.y = this.tankmateTabs.y - TANKMATE_MENU_HEIGHT - 2;
         this.tankmateDrawHistory();
      }

      private function tankmateClearHistory() : void
      {
         this.tankmateClear(this.tankmateHistory);
         this.tankmateHistory.graphics.clear();
         for each(var row:BattleMessage in this.tankmateRows)
         {
            row.dispose();
         }
         this.tankmateRows.length = 0;
      }

      private function tankmateDrawHistory() : void
      {
         this.tankmateClearHistory();
         if(this.tankmateSelected == "")
         {
            return;
         }
         var y:int = TANKMATE_HISTORY_HEIGHT - 1;
         this.tankmateHistoryStart = this.tankmateHistoryEnd;
         this.tankmateHistory.scrollRect = new Rectangle(0,0,this.tankmateAvailableWidth + 40,TANKMATE_HISTORY_HEIGHT);
         if(this.tankmateLines.length == 0)
         {
            y -= this.tankmateAddHistoryRow('',this.tankmateLabels.empty,true,y);
         }
         var partner:String = this.tankmateName(this.tankmateSelected);
         for(var index:int = this.tankmateHistoryEnd - 1; index >= 0 && y > 0; index--)
         {
            var line:Array = this.tankmateLines[index];
            var outgoing:Boolean = line[0];
            y -= this.tankmateAddHistoryRow(outgoing ? this.tankmateOwnName : partner,line[1],outgoing,y);
            this.tankmateHistoryStart = index;
         }
         this.tankmateHistory.graphics.beginFill(0,0);
         this.tankmateHistory.graphics.drawRect(0,Math.max(0,y),this.tankmateAvailableWidth,
                                               TANKMATE_HISTORY_HEIGHT - Math.max(0,y));
         this.tankmateHistory.graphics.endFill();
         this.tankmateUpdateHistoryButtons();
      }

      private function tankmateAddHistoryRow(sender:String, body:String, outgoing:Boolean, bottom:int) : int
      {
         var row:BattleMessage = new BattleMessage(-1,1,1,1,-1,null,null,this.tankmateAvailableWidth);
         row.setRenderer(outgoing ? BATTLE_MESSAGES_CONSTS.SELF_MESSAGE_RENDERER : BATTLE_MESSAGES_CONSTS.GREEN_MESSAGE_RENDERER);
         var label:String = sender == '' ? '' : '<font color="#e3ba78">' + this.tankmateEscape(sender) + ':</font> ';
         row.setMessageData(label + '<font color="#f1ead9">' + this.tankmateEscape(body) + '</font>');
         row.x = 0;
         row.y = bottom - row.height;
         row.setState(BattleMessage.STATE_VISIBLE_WHEEL_MES,true);
         this.tankmateHistory.addChildAt(row.messageField,0);
         this.tankmateHistory.addChildAt(row.background,0);
         this.tankmateRows.push(row);
         return row.height;
      }

      private function tankmateUpdateHistoryButtons() : void
      {
         this.historyUpBtn.enabled = this.tankmateHistoryStart > 0;
         this.historyDownBtn.enabled = this.historyLastMessageBtn.enabled = this.tankmateHistoryEnd < this.tankmateLines.length;
      }

      private function tankmateDrawTabs() : void
      {
         this.tankmateClear(this.tankmateTabs);
         this.tankmateTabs.visible = this.tankmateEnabled;
         var railWidth:int = this.tankmateInputWidth();
         this.tankmateSyncTabAlpha();
         this.tankmatePanel(this.tankmateTabs,railWidth,TANKMATE_ROW,0.86);
         this.tankmateButton(this.tankmateTabs,this.tankmateLabels.battle,1,37,this.tankmateSelected == "",this.tankmateMain);
         var available:int = railWidth - 62;
         var overflowWidth:int = 24;
         var count:int = this.tankmateConversations.length;
         var reserved:int = count > 2 ? overflowWidth : 0;
         var tabWidth:int = Math.min(96,Math.max(64,int((available - reserved) / Math.max(1,Math.min(2,count)))));
         var slots:int = Math.max(1,int((available - overflowWidth) / tabWidth));
         if(this.tankmateConversations.length * tabWidth <= available)
         {
            slots = this.tankmateConversations.length;
         }
         var visibleTabs:Array = this.tankmateConversations.slice(0,slots);
         var others:Array = this.tankmateConversations.slice(slots);
         for(var index:int = 0; index < others.length; index++)
         {
            if(others[index][0] == this.tankmateSelected)
            {
               var selected:Array = others[index];
               others[index] = visibleTabs[slots - 1];
               visibleTabs[slots - 1] = selected;
               break;
            }
         }
         var x:int = 38;
         for each(var item:Array in visibleTabs)
         {
            var active:Boolean = item[0] == this.tankmateSelected;
            this.tankmateButton(this.tankmateTabs,item[1],x,tabWidth - 15,active,
                                this.tankmateSwitch(item[0]),"",int(item[2]));
            this.tankmateButton(this.tankmateTabs,"",x + tabWidth - 15,15,active,this.tankmateClose(item[0]),"close");
            x += tabWidth;
         }
         if(others.length > 0)
         {
            var unread:int;
            for each(item in others)
            {
               unread += int(item[2]);
            }
            this.tankmateButton(this.tankmateTabs,"",railWidth - 47,24,false,
                                this.tankmateOverflow(others),"more",unread);
         }
         this.tankmateButton(this.tankmateTabs,"",railWidth - 23,22,false,this.tankmatePick,"add");
      }

      private function tankmateShowMenu(items:Array, searchable:Boolean) : void
      {
         this.tankmateCloseMenu();
         this.tankmateMenu.visible = true;
         this.tankmateSyncTabAlpha();
         var width:int = this.tankmateInputWidth();
         this.tankmatePanel(this.tankmateMenu,width,TANKMATE_MENU_HEIGHT,0.98);
         var title:TextField = this.tankmateText(width - 44,21,TANKMATE_ACCENT);
         title.x = 8;
         title.y = 2;
         title.text = searchable ? this.tankmateLabels.picker : this.tankmateLabels.overflow;
         this.tankmateMenu.addChild(title);
         this.tankmateContacts = items;
         this.tankmateResults = new Sprite();
         this.tankmateResults.y = searchable ? 52 : 25;
         this.tankmateMenu.addChild(this.tankmateResults);
         this.tankmateMenu.addEventListener(MouseEvent.MOUSE_WHEEL,this.tankmateScrollMenu);
         this.tankmateButton(this.tankmateMenu,"",width - 25,24,false,this.tankmateCloseMenu,"close");
         if(searchable)
         {
            this.tankmatePickerOwnsFocus = !this.isEnterButtonPressed;
            if(this.tankmatePickerOwnsFocus)
            {
               super.as_toggleCtrlPressFlag(false);
               this.focusReceivedS();
            }
            this.tankmateSearch = this.tankmateText(width - 16,TANKMATE_ROW,TANKMATE_TEXT);
            this.tankmateSearch.x = 8;
            this.tankmateSearch.y = 25;
            this.tankmateSearch.type = TextFieldType.INPUT;
            this.tankmateSearch.selectable = true;
            this.tankmateSearch.mouseEnabled = true;
            this.tankmateSearch.border = true;
            this.tankmateSearch.borderColor = TANKMATE_EDGE;
            this.tankmateSearch.background = true;
            this.tankmateSearch.backgroundColor = TANKMATE_INK;
            this.tankmateSearch.addEventListener(FocusEvent.FOCUS_IN,this.tankmateSearchFocus);
            this.tankmateSearch.addEventListener(FocusEvent.FOCUS_OUT,this.tankmateSearchFocus);
            this.tankmateSearch.addEventListener(Event.CHANGE,this.tankmateFilter);
            this.tankmateMenu.addChild(this.tankmateSearch);
            this.tankmateSearchHint = this.tankmateText(width - 23,TANKMATE_ROW,TANKMATE_MUTED);
            this.tankmateSearchHint.x = 10;
            this.tankmateSearchHint.y = 25;
            this.tankmateSearchHint.text = this.tankmateLabels.search;
            this.tankmateMenu.addChild(this.tankmateSearchHint);
            dispatchEvent(new FocusRequestEvent(FocusRequestEvent.REQUEST_FOCUS,this));
         }
         this.tankmateDrawResults();
      }

      private function tankmateInputWidth() : int
      {
         return Math.round(this.itemBackground.width);
      }

      private function tankmateDrawResults() : void
      {
         this.tankmateClear(this.tankmateResults);
         var width:int = this.tankmateInputWidth();
         var query:String = this.tankmateSearch == null ? "" : this.tankmateSearch.text.toLowerCase();
         var matching:Array = [];
         for each(var item:Array in this.tankmateContacts)
         {
            if(String(item[1]).toLowerCase().indexOf(query) >= 0)
            {
               matching.push(item);
            }
         }
         var rows:int = this.tankmateSearch == null ? 6 : 5;
         this.tankmateOffset = Math.min(this.tankmateOffset,Math.max(0,matching.length - rows));
         for(var index:int = this.tankmateOffset; index < Math.min(matching.length,this.tankmateOffset + rows); index++)
         {
            item = matching[index];
            var row:Sprite = new Sprite();
            row.y = (index - this.tankmateOffset) * TANKMATE_ROW;
            this.tankmateResults.addChild(row);
            var handler:Function = this.tankmateSearch != null ? this.tankmateOpen(item[0]) : this.tankmateSwitch(item[0]);
            this.tankmateButton(row,item[1],5,width - 10,false,handler,"row",int(item[2]));
         }
         if(matching.length == 0)
         {
            var empty:TextField = this.tankmateText(width - 16,TANKMATE_ROW,TANKMATE_MUTED);
            empty.x = 8;
            empty.text = this.tankmateLabels.noResults;
            this.tankmateResults.addChild(empty);
         }
      }

      private function tankmateCloseMenu(restoreFocus:Boolean = true) : void
      {
         if(this.tankmateMenu == null || !this.tankmateMenu.visible)
         {
            return;
         }
         var hadSearch:Boolean = this.tankmateSearch != null;
         if(hadSearch)
         {
            this.tankmateSearch.removeEventListener(Event.CHANGE,this.tankmateFilter);
            this.tankmateSearch.removeEventListener(FocusEvent.FOCUS_IN,this.tankmateSearchFocus);
            this.tankmateSearch.removeEventListener(FocusEvent.FOCUS_OUT,this.tankmateSearchFocus);
         }
         this.tankmateMenu.removeEventListener(MouseEvent.MOUSE_WHEEL,this.tankmateScrollMenu);
         this.tankmateClear(this.tankmateMenu);
         this.tankmateMenu.graphics.clear();
         this.tankmateMenu.visible = false;
         this.tankmateSyncTabAlpha();
         this.tankmateSearch = null;
         this.tankmateSearchHint = null;
         this.tankmateResults = null;
         this.tankmateOffset = 0;
         if(hadSearch && restoreFocus)
         {
            if(this.tankmatePickerOwnsFocus)
            {
               this.focusLostS();
               dispatchEvent(new Event(REMOVE_FOCUS));
            }
            else
            {
               dispatchEvent(new FocusRequestEvent(FocusRequestEvent.REQUEST_FOCUS,this));
            }
         }
         this.tankmatePickerOwnsFocus = false;
      }

      private function tankmateFilter(event:Event) : void
      {
         this.tankmateSearchHint.visible = this.tankmateSearch.text == "";
         this.tankmateOffset = 0;
         this.tankmateDrawResults();
      }

      private function tankmateSearchFocus(event:FocusEvent) : void
      {
         this.tankmateSearch.borderColor = event.type == FocusEvent.FOCUS_IN ? TANKMATE_ACCENT : TANKMATE_EDGE;
      }

      private function tankmateScrollMenu(event:MouseEvent) : void
      {
         this.tankmateOffset = Math.max(0,this.tankmateOffset + (event.delta < 0 ? 1 : -1));
         this.tankmateDrawResults();
         event.stopPropagation();
      }

      private function tankmateScrollHistory(event:MouseEvent) : void
      {
         this.tankmateStepHistory(event.delta > 0 ? -1 : 1);
         event.stopPropagation();
         event.preventDefault();
      }

      override public function onButtonPress(button:Object) : void
      {
         if(this.tankmateSelected == "")
         {
            super.onButtonPress(button);
         }
         else if(button.name == this.historyUpBtn.name)
         {
            this.tankmateStepHistory(-1);
         }
         else if(button.name == this.historyDownBtn.name)
         {
            this.tankmateStepHistory(1);
         }
         else if(button.name == this.historyLastMessageBtn.name)
         {
            this.tankmateHistoryEnd = this.tankmateLines.length;
            this.tankmateDrawHistory();
         }
      }

      private function tankmateStepHistory(step:int) : void
      {
         if((step < 0 && this.tankmateHistoryStart == 0) ||
            (step > 0 && this.tankmateHistoryEnd == this.tankmateLines.length))
         {
            return;
         }
         this.tankmateHistoryEnd += step;
         this.tankmateDrawHistory();
      }

      private function tankmateSaveDraft(event:Event) : void
      {
         if(this.tankmateSelected != "")
         {
            super.sendMessageToChannelS(-104,this.tankmateSelected + "\n" + this.messageInputField.text);
         }
      }

      private function tankmateMain() : void
      {
         this.tankmateSaveDraft(null);
         super.sendMessageToChannelS(-101,"");
         this.tankmateCloseMenu();
      }

      private function tankmatePick() : void
      {
         this.tankmateSaveDraft(null);
         super.sendMessageToChannelS(-100,"");
      }

      private function tankmateSwitch(id:String) : Function
      {
         return function():void
         {
            tankmateSaveDraft(null);
            if(tankmateAction(-101,id))
            {
               as_focusTankmateConversation();
            }
         };
      }

      private function tankmateOpen(id:String) : Function
      {
         return function():void
         {
            tankmateSaveDraft(null);
            if(!tankmateAction(-102,id))
            {
               tankmateCloseMenu();
               tankmateStatus.text = tankmateLabels.unavailable;
            }
         };
      }

      private function tankmateClose(id:String) : Function
      {
         return function():void { tankmateAction(-103,id); };
      }

      private function tankmateOverflow(items:Array) : Function
      {
         return function():void { tankmateShowMenu(items,false); };
      }

      private function tankmateAction(action:int, id:String) : Boolean
      {
         return super.sendMessageToChannelS(action,id);
      }

      private function tankmateName(id:String) : String
      {
         for each(var item:Array in this.tankmateConversations)
         {
            if(item[0] == id)
            {
               return item[1];
            }
         }
         return "";
      }

      private function tankmateEscape(text:String) : String
      {
         return text.split("&").join("&amp;").split("<").join("&lt;").split(">").join("&gt;");
      }

      private function tankmateText(width:int, height:int, color:uint) : TextField
      {
         var text:TextField = new TextField();
         var stockFont:String = this.messageInputField.defaultTextFormat.font;
         text.embedFonts = this.messageInputField.embedFonts;
         text.defaultTextFormat = new TextFormat(stockFont != null ? stockFont : "$TextFont",12,color);
         text.width = width;
         text.height = height;
         text.selectable = false;
         text.mouseEnabled = false;
         return text;
      }

      private function tankmatePanel(surface:Sprite, width:int, height:int, opacity:Number) : void
      {
         var gradient:Matrix = new Matrix();
         gradient.createGradientBox(width,height,Math.PI / 2);
         surface.graphics.clear();
         surface.graphics.beginGradientFill(GradientType.LINEAR,[0x28251c,TANKMATE_INK],
                                            [opacity,opacity],[0,255],gradient);
         surface.graphics.drawRect(0,0,width,height);
         surface.graphics.endFill();
         surface.graphics.lineStyle(1,TANKMATE_EDGE,0.85);
         surface.graphics.drawRect(0.5,0.5,width - 1,height - 1);
      }

      private function tankmateButton(container:Sprite, label:String, x:int, width:int, active:Boolean,
                                      handler:Function, kind:String = "", unread:int = 0) : void
      {
         var button:Sprite = new Sprite();
         button.x = x;
         button.buttonMode = true;
         button.mouseChildren = false;
         var paint:Function = function(hover:Boolean):void
         {
            tankmatePaintButton(button,width,active,hover,kind,unread > 0);
         };
         paint(false);
         if(label != "")
         {
            var text:TextField = this.tankmateText(width - (unread > 0 ? 22 : 5),TANKMATE_ROW,
                                                  active ? TANKMATE_TEXT : TANKMATE_MUTED);
            text.x = 4;
            text.y = 2;
            text.text = label;
            var length:int = label.length;
            while(text.textWidth > text.width - 4 && length > 1)
            {
               length--;
               text.text = label.substr(0,length) + "\u2026";
            }
            button.addChild(text);
         }
         if(unread > 0)
         {
            var count:TextField = this.tankmateText(17,18,TANKMATE_INK);
            count.defaultTextFormat = new TextFormat(count.defaultTextFormat.font,10,TANKMATE_INK,true,
                                                     null,null,null,null,"center");
            count.x = width - 19;
            count.y = 3;
            count.text = unread > 9 ? "9+" : String(unread);
            button.addChild(count);
         }
         button.addEventListener(MouseEvent.ROLL_OVER,function(event:MouseEvent):void { paint(true); });
         button.addEventListener(MouseEvent.ROLL_OUT,function(event:MouseEvent):void { paint(false); });
         button.addEventListener(MouseEvent.CLICK,function(event:MouseEvent):void
         {
            event.stopPropagation();
            handler();
         });
         container.addChild(button);
      }

      private function tankmatePaintButton(button:Sprite, width:int, active:Boolean, hover:Boolean,
                                           kind:String, unread:Boolean) : void
      {
         button.graphics.clear();
         button.graphics.beginFill(active || hover ? 0x665235 : TANKMATE_INK,
                                   hover ? 0.76 : (active ? 0.55 : 0));
         button.graphics.drawRect(0,1,width,TANKMATE_ROW - 2);
         button.graphics.endFill();
         if(active || hover)
         {
            button.graphics.beginFill(TANKMATE_ACCENT,active ? 1 : 0.5);
            button.graphics.drawRect(0,TANKMATE_ROW - 2,width,1);
            button.graphics.endFill();
         }
         else if(kind == "row" || kind == "add" || kind == "more")
         {
            button.graphics.lineStyle(1,TANKMATE_EDGE,0.52);
            if(kind == "row")
            {
               button.graphics.moveTo(3,TANKMATE_ROW - 1);
               button.graphics.lineTo(width - 3,TANKMATE_ROW - 1);
            }
            else
            {
               button.graphics.moveTo(0,4);
               button.graphics.lineTo(0,TANKMATE_ROW - 4);
            }
         }
         var center:Number = kind == "more" && unread ? 4 : width / 2;
         var middle:int = 11;
         var ink:uint = hover || kind == "add" ? TANKMATE_ACCENT : TANKMATE_MUTED;
         if(kind == "close")
         {
            button.graphics.lineStyle(1,ink,1);
            button.graphics.moveTo(center - 3,middle - 3);
            button.graphics.lineTo(center + 3,middle + 3);
            button.graphics.moveTo(center - 3,middle + 3);
            button.graphics.lineTo(center + 3,middle - 3);
         }
         else if(kind == "add")
         {
            button.graphics.lineStyle(1,ink,1);
            button.graphics.moveTo(center - 4,middle);
            button.graphics.lineTo(center + 4,middle);
            button.graphics.moveTo(center,middle - 4);
            button.graphics.lineTo(center,middle + 4);
         }
         else if(kind == "more")
         {
            button.graphics.lineStyle();
            button.graphics.beginFill(ink);
            button.graphics.drawCircle(center - 3,middle,1);
            button.graphics.drawCircle(center,middle,1);
            button.graphics.drawCircle(center + 3,middle,1);
            button.graphics.endFill();
         }
         if(unread)
         {
            button.graphics.lineStyle();
            button.graphics.beginFill(TANKMATE_ACCENT);
            button.graphics.drawRoundRect(width - 19,4,17,14,4);
            button.graphics.endFill();
         }
      }

      private function tankmateClear(container:Sprite) : void
      {
         while(container.numChildren > 0)
         {
            container.removeChildAt(container.numChildren - 1);
         }
      }
