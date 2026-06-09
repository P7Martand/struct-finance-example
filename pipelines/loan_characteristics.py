from prophecy_pipeline_sdk.graph import *
from prophecy_pipeline_sdk.properties import *
args = PipelineArgs(label = "loan_characteristics", version = 1, auto_layout = False)

with Pipeline(args) as pipeline:
    condition_profile_data = Process(name = "condition_profile_data", properties = Visualize(), output_ports = None)
    lc_loan_tape = Process(
        name = "lc_loan_tape",
        properties = Dataset(table = Dataset.DBTSource(name = "loan_tape", sourceType = "Seed")),
        input_ports = None
    )
    loan_characteristics__cp_condition_profile = Process(
        name = "loan_characteristics__cp_condition_profile",
        properties = ModelTransform(modelName = "loan_characteristics__cp_condition_profile")
    )
    loan_characteristics__en_enriched = Process(
        name = "loan_characteristics__en_enriched",
        properties = ModelTransform(modelName = "loan_characteristics__en_enriched")
    )
    loan_characteristics__rp_rate_profile = Process(
        name = "loan_characteristics__rp_rate_profile",
        properties = ModelTransform(modelName = "loan_characteristics__rp_rate_profile")
    )
    loan_characteristics__tp_term_profile = Process(
        name = "loan_characteristics__tp_term_profile",
        properties = ModelTransform(modelName = "loan_characteristics__tp_term_profile")
    )
    rate_profile_data = Process(name = "rate_profile_data", properties = Visualize(), output_ports = None)
    term_profile_data = Process(name = "term_profile_data", properties = Visualize(), output_ports = None)
    loan_characteristics__cp_condition_profile >> condition_profile_data
    loan_characteristics__tp_term_profile >> term_profile_data
    (
        loan_characteristics__en_enriched._out(0)
        >> [loan_characteristics__cp_condition_profile._in(0), loan_characteristics__tp_term_profile._in(0),
              loan_characteristics__rp_rate_profile._in(0)]
    )
    loan_characteristics__rp_rate_profile >> rate_profile_data
    lc_loan_tape >> loan_characteristics__en_enriched
