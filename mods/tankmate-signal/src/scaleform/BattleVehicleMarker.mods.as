      private var tankmateFriendColor:int = -1;
      private var tankmateFriendNamesTinted:Boolean;
      private var tankmateFriendFilter:ColorMatrixFilter;
      private var tankmateVehicleIconFilters:Array;
      private var tankmateTypeIconFilters:Array;

      public function setTankmateFriendColor(color:int) : void
      {
         this.tankmateFriendColor = color;
         this.tankmateFriendFilter = color >= 0 ? this.makeTankmateFriendFilter(uint(color)) : null;
         this.updateIconColor();
      }

      private function applyTankmateFriendColor() : void
      {
         var tintActive:Boolean = this.tankmateFriendFilter != null && !this.vehicleDestroyed;
         if(tintActive)
         {
            var tint:ColorTransform = new ColorTransform();
            tint.color = uint(this.tankmateFriendColor);
            this.vehicleNameField.transform.colorTransform = tint;
            this.playerNameField.transform.colorTransform = tint;
            this.tankmateFriendNamesTinted = true;
            if(this.tankmateVehicleIconFilters == null)
            {
               this.tankmateVehicleIconFilters = this.vehicleIcon.filters;
            }
            this.vehicleIcon.filters = this.tankmateVehicleIconFilters.concat(this.tankmateFriendFilter);
            this.healthBar.setTankmateHealthFilter(this.tankmateFriendFilter);
         }
         else if(this.tankmateFriendNamesTinted)
         {
            this.vehicleNameField.transform.colorTransform = new ColorTransform();
            this.playerNameField.transform.colorTransform = new ColorTransform();
            this.tankmateFriendNamesTinted = false;
            this.vehicleIcon.filters = this.tankmateVehicleIconFilters;
            this.tankmateVehicleIconFilters = null;
            this.healthBar.setTankmateHealthFilter(null);
         }
         this.applyTankmateFriendTypeIcon();
      }

      private function applyTankmateFriendTypeIcon() : void
      {
         if(this.tankmateFriendFilter != null && !this.vehicleDestroyed)
         {
            if(this.tankmateTypeIconFilters == null)
            {
               this.tankmateTypeIconFilters = this.marker.vehicleTypeIcon.filters;
            }
            this.marker.vehicleTypeIcon.filters = this.tankmateTypeIconFilters.concat(this.tankmateFriendFilter);
         }
         else if(this.tankmateTypeIconFilters != null)
         {
            this.marker.vehicleTypeIcon.filters = this.tankmateTypeIconFilters;
            this.tankmateTypeIconFilters = null;
         }
      }

      private function makeTankmateFriendFilter(rgb:uint) : ColorMatrixFilter
      {
         var red:Number = ((rgb >> 16) & 255) / 255;
         var green:Number = ((rgb >> 8) & 255) / 255;
         var blue:Number = (rgb & 255) / 255;
         // Map the stock asset's dominant channel onto the friend hue.
         // Its darkest pixels and antialiased edges keep their depth.
         return green > red
            ? new ColorMatrixFilter([0,red,0,0,0, 0,green,0,0,0, 0,blue,0,0,0, 0,0,0,1,0])
            : new ColorMatrixFilter([red,0,0,0,0, green,0,0,0,0, blue,0,0,0,0, 0,0,0,1,0]);
      }
