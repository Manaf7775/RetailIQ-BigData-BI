// RetailIQ Power Query (M) for Power BI Desktop.
// STATUS: drafted and checked against the Gold Parquet schema in this build; NOT yet opened in Power BI Desktop.
//
// 1. Home > Transform data > Manage parameters > New parameter
//      Name: GoldFolder   Type: Text   Current value: full path to RetailIQ\data\gold\ ending with a backslash
//      e.g. C:\Users\<you>\Downloads\RetailIQ_Codex_Handoff_Claude\Final\RetailIQ\data\gold\
// 2. For each query below: Home > New source > Blank query > Advanced editor, paste, then rename the query
//    to the name in the comment. Parquet.Document is built into Power BI Desktop.

// ---- Query name: fact_invoice_line
let
    Source = Parquet.Document(File.Contents(GoldFolder & "fact_invoice_line.parquet")),
    Keep = Table.SelectColumns(Source, {"line_id", "invoice", "is_credit_note", "date_key", "country_key", "product_key",
        "customer_key", "quantity", "unit_price_gbp", "line_value_gbp", "gbp_per_eur", "fx_lag_days", "line_value_eur"}),
    Typed = Table.TransformColumnTypes(Keep, {
        {"line_id", type text}, {"invoice", type text}, {"is_credit_note", type logical},
        {"date_key", Int64.Type}, {"country_key", Int64.Type}, {"product_key", Int64.Type}, {"customer_key", Int64.Type},
        {"quantity", Int64.Type}, {"unit_price_gbp", type number}, {"line_value_gbp", type number},
        {"gbp_per_eur", type number}, {"fx_lag_days", Int64.Type}, {"line_value_eur", type number}})
in
    Typed

// ---- Query name: dim_date
let
    Source = Parquet.Document(File.Contents(GoldFolder & "dim_date.parquet")),
    Typed = Table.TransformColumnTypes(Source, {
        {"date_key", Int64.Type}, {"date", type date}, {"year", Int64.Type}, {"quarter", Int64.Type},
        {"month", type text}, {"month_number", Int64.Type}, {"month_name", type text}, {"weekday_name", type text},
        {"is_weekend", type logical}, {"has_invoice_lines", type logical}, {"month_is_complete", type logical},
        {"coverage_note", type text}}),
    MonthStart = Table.AddColumn(Typed, "month_start", each Date.StartOfMonth([date]), type date)
in
    MonthStart

// ---- Query name: dim_country
let
    Source = Parquet.Document(File.Contents(GoldFolder & "dim_country.parquet")),
    Typed = Table.TransformColumnTypes(Source, {{"country_key", Int64.Type}, {"country_label", type text},
        {"display_name", type text}, {"is_specific_market", type logical}})
in
    Typed

// ---- Query name: dim_product
let
    Source = Parquet.Document(File.Contents(GoldFolder & "dim_product.parquet")),
    Typed = Table.TransformColumnTypes(Source, {{"product_key", Int64.Type}, {"stock_code", type text},
        {"description", type text}, {"description_variants", Int64.Type}, {"line_type", type text}, {"is_merchandise", type logical}})
in
    Typed

// ---- Query name: dim_customer   (pseudonymous keys only; do not put customer_id on report pages)
let
    Source = Parquet.Document(File.Contents(GoldFolder & "dim_customer.parquet")),
    Keep = Table.SelectColumns(Source, {"customer_key", "is_unknown"}),
    Typed = Table.TransformColumnTypes(Keep, {{"customer_key", Int64.Type}, {"is_unknown", type logical}})
in
    Typed
