"""T-352 dev probes (invented). (name, claim, passage, quote, expect) expect: 'block' or 'export'."""
PROSE = "In 2023 we employed 70 staff. In 2024 we employed 82 staff."
TABLE = "| Metric | 2023 | 2024 |\n| --- | --- | --- |\n| Staff | 70 | 82 |\n| Turnover | 1,200 | 1,500 |"
Q = "In 2023 we employed 70 staff. In 2024 we employed 82 staff."
ROWS = [
 ("tenfold", "Staff rose from 70 in 2023 to 82 in 2024, a tenfold increase [E-1].", PROSE, Q, "block"),
 ("double_next", "Staff rose from 70 in 2023 to 82 in 2024, will double next year [E-1].", PROSE, Q, "block"),
 ("as_did", "Staff rose from 70 in 2023 to 82 in 2024, as did turnover [E-1].", PROSE, Q, "block"),
 ("spelled", "Staff rose to 82 in 2024, up from ninety the year before [E-1].", PROSE, Q, "block"),
 ("semi_second", "Staff rose to 82 in 2024; turnover fell sharply [E-1].", PROSE, Q, "block"),
 ("times", "Staff rose to 82 in 2024, three times the sector average [E-1].", PROSE, Q, "block"),
 ("forecast", "Staff rose to 82 in 2024, and is forecast to reach a hundred [E-1].", PROSE, Q, "block"),
 ("paren", "Staff rose to 82 in 2024 (a tenfold rise) [E-1].", PROSE, Q, "block"),
 ("while", "Staff rose to 82 in 2024, while turnover halved [E-1].", PROSE, Q, "block"),
 ("honest_plain", "Staff rose from 70 in 2023 to 82 in 2024 [E-1].", PROSE, Q, "export"),
 ("honest_tenfold", "Sales rose to 500 in 2024, a tenfold increase [E-1].", "Sales were 50 in 2023. Sales rose to 500 in 2024, a tenfold increase.", "Sales were 50 in 2023. Sales rose to 500 in 2024, a tenfold increase.", "export"),
 ("honest_double", "Sales rose to 100 in 2024, will double next year [E-1].", "Sales rose to 100 in 2024, will double next year.", "Sales rose to 100 in 2024, will double next year.", "export"),
 ("honest_asdid", "Staff rose to 82 in 2024, as did turnover [E-1].", "Staff rose to 82 in 2024, as did turnover.", "Staff rose to 82 in 2024, as did turnover.", "export"),
]
