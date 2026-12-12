      private var tankmateHealthFilter:ColorMatrixFilter;
      private var tankmateHealthBarFilters:Array;

      public function setTankmateHealthFilter(tint:ColorMatrixFilter) : void
      {
         if(tint != this.tankmateHealthFilter)
         {
            this.tankmateHealthFilter = tint;
            this.applyTankmateHealthFilter();
         }
      }

      private function applyTankmateHealthFilter() : void
      {
         if(this.healthBar == null)
         {
            return;
         }
         if(this.tankmateHealthFilter != null)
         {
            if(this.tankmateHealthBarFilters == null)
            {
               this.tankmateHealthBarFilters = this.healthBar.filters;
            }
            this.healthBar.filters = this.tankmateHealthBarFilters.concat(this.tankmateHealthFilter);
         }
         else if(this.tankmateHealthBarFilters != null)
         {
            this.healthBar.filters = this.tankmateHealthBarFilters;
            this.tankmateHealthBarFilters = null;
         }
      }
