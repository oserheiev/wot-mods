      private var tankmateRowTints:Dictionary = new Dictionary(true);

      public function tintTankmateFriends(colors:Object) : void
      {
         var previous:Dictionary = this.tankmateRowTints;
         this.tankmateRowTints = new Dictionary(true);
         if(colors != null)
         {
            for each(var holder:IPlayersPanelListItemHolder in this.items)
            {
               if(colors.hasOwnProperty(holder.vehicleID.toString()))
               {
                  var row:BasePlayersPanelListItem = holder.getListItem() as BasePlayersPanelListItem;
                  if(row != null)
                  {
                     var fields:Array = [row.playerNameFullTF,row.playerNameCutTF,row.vehicleTF];
                     for each(var field:TextField in fields)
                     {
                        this.tintTankmateRosterField(field,uint(colors[holder.vehicleID]),previous);
                     }
                  }
               }
            }
         }
         for(var restored:Object in previous)
         {
            restored.transform.colorTransform = previous[restored];
         }
      }

      private function tintTankmateRosterField(field:TextField, rgb:uint, previous:Dictionary) : void
      {
         if(field != null)
         {
            var original:ColorTransform = previous[field] as ColorTransform;
            if(original == null)
            {
               original = field.transform.colorTransform;
            }
            delete previous[field];
            this.tankmateRowTints[field] = original;
            var tint:ColorTransform = new ColorTransform();
            tint.color = rgb;
            tint.alphaMultiplier = original.alphaMultiplier;
            tint.alphaOffset = original.alphaOffset;
            field.transform.colorTransform = tint;
         }
      }
