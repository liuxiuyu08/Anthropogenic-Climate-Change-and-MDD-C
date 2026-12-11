* Export an existing sample-selection audit table to CSV.
version 15.1

local root "~"

use "`root'/sample_selection_flow.dta", clear
export delimited using "`root'/sample_selection_flow.csv", replace
