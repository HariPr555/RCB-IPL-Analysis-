// RCB IPL 2025-2026 Power BI CSV import template
// Paste into a blank Power Query (M) query named "RCB_Data".
// Change only pDataFolder to the folder containing the generated CSV files.
// The output is a record of tables. Create one query per table using: = RCB_Data[DimDate]

let
    pDataFolder = "C:\\RCB-IPL-Analysis\\data\\generated",

    RequiredFiles = {
        "DimDate.csv",
        "DimMatch_RCB.csv",
        "DimPlayer.csv",
        "DimTeam.csv",
        "FactDelivery_RCB.csv",
        "FactBattingInnings_RCB.csv",
        "FactBowlingInnings_RCB.csv",
        "FactTeamInnings_RCB.csv",
        "FactWicket_RCB.csv",
        "FactPartnership_RCB.csv",
        "DataQuality.csv",
        "ValidationChecks.csv",
        "FieldAvailability.csv",
        "PlayerAliasReview.csv",
        "ScorecardReconciliation.csv",
        "PlayerScorecardReconciliation.csv",
        "OfficialScorecardValidation.csv"
    },

    FolderContents = Folder.Files(pDataFolder),

    LoadCsv = (fileName as text) as table =>
        let
            Matches = Table.SelectRows(FolderContents, each [Name] = fileName),
            FileBinary =
                if Table.RowCount(Matches) = 0
                then error "Required CSV not found in pDataFolder: " & fileName
                else Matches{0}[Content],
            Parsed = Csv.Document(
                FileBinary,
                [Delimiter = ",", Encoding = 65001, QuoteStyle = QuoteStyle.Csv]
            ),
            Promoted = Table.PromoteHeaders(Parsed, [PromoteAllScalars = true])
        in
            Promoted,

    Loaded = List.Transform(RequiredFiles, each [Name = Text.BeforeDelimiter(_, ".csv"), Data = LoadCsv(_)]),
    Output = Record.FromList(List.Transform(Loaded, each [Data]), List.Transform(Loaded, each [Name]))
in
    Output

/*
After creating RCB_Data, create reference queries with these expressions:
    DimDate = RCB_Data[DimDate]
    DimMatch_RCB = RCB_Data[DimMatch_RCB]
    DimPlayer = RCB_Data[DimPlayer]
    DimTeam = RCB_Data[DimTeam]
    FactDelivery = RCB_Data[FactDelivery_RCB]
    FactBattingInnings = RCB_Data[FactBattingInnings_RCB]
    FactBowlingInnings = RCB_Data[FactBowlingInnings_RCB]
    FactTeamInnings = RCB_Data[FactTeamInnings_RCB]
    FactWicket = RCB_Data[FactWicket_RCB]
    FactPartnership = RCB_Data[FactPartnership_RCB]
    DataQuality = RCB_Data[DataQuality]
    ValidationChecks = RCB_Data[ValidationChecks]
    FieldAvailability = RCB_Data[FieldAvailability]
    PlayerAliasReview = RCB_Data[PlayerAliasReview]
    ScorecardReconciliation = RCB_Data[ScorecardReconciliation]
    PlayerScorecardReconciliation = RCB_Data[PlayerScorecardReconciliation]
    OfficialScorecardValidation = RCB_Data[OfficialScorecardValidation]

Do not import DimMatch_2025.csv and DimMatch_2026.csv as additional active match
dimensions; DimMatch_RCB.csv is the combined match dimension. Apply data types
after loading, using the column definitions in the model guide. Keep all source
and review-status columns. Missing official values must remain null, not zero.
*/
