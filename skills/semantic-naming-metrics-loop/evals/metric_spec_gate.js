// Narrow reference compiler for expired-record existential entity shares. No SQL or semantic truth certification.
function compileExpiredRecordShare(spec, contract) {
  const errors = [];
  const obj = x => x !== null && typeof x === "object" && !Array.isArray(x);
  const word = x => typeof x === "string" && /^[a-z][a-z0-9_]*$/.test(x);
  const nonempty = x => typeof x === "string" && x.trim().length > 0;
  const failed = () => ({verdict:"FAIL",errors});
  if (!obj(spec) || !obj(contract)) {
    errors.push("invalid_object"); return failed();
  }
  const specKeys = ["name","grain","fields","population","outcome","mode","as_of","decision","falsifier"];
  const roles = ["subject_key","record_key","eligibility_time","event_time"];
  const validMode = ["observed_event","adjudicated_positive"].includes(contract.mode);
  if (!validMode || !word(contract.grain) || !word(contract.record_grain) ||
      contract.as_of !== ":as_of" || !Array.isArray(contract.available_fields) ||
      !contract.available_fields.every(word) || !obj(contract.known_roles)) {
    errors.push("invalid_trusted_contract"); return failed();
  }
  if (contract.mode === "adjudicated_positive") roles.push("prior_baseline","evidence_reference","adjudication_status","adjudication_time","request_time","baseline_time","evidence_available_time");
  if (Object.keys(spec).some(k => !specKeys.includes(k)) || specKeys.some(k => !Object.hasOwn(spec,k))) errors.push("spec_shape_mismatch");
  if (spec.mode !== contract.mode) errors.push("mode_mismatch");
  if (spec.grain !== contract.grain) errors.push("grain_mismatch");
  if (spec.as_of !== contract.as_of) errors.push("cutoff_mismatch");
  if (!word(spec.name) || !spec.name.endsWith("_ratio")) errors.push("ratio_name_invalid");
  else if (contract.require_grain_in_name === true && !spec.name.split("_").includes(contract.grain)) errors.push("name_grain_missing");
  for (const k of ["population","outcome","decision","falsifier"]) if (!nonempty(spec[k])) errors.push("missing_text:"+k);
  if (!obj(spec.fields)) {errors.push("fields_invalid");return failed();}
  if (Object.keys(spec.fields).some(k=>!roles.includes(k))) errors.push("unexpected_field_role");
  for (const r of roles) if (!word(spec.fields[r])) errors.push("missing_or_invalid_role:"+r);
  for (const [role,field] of Object.entries(contract.known_roles)) {
    if (!roles.includes(role) || !word(field) || !contract.available_fields.includes(field)) errors.push("invalid_trusted_binding:"+role);
    else if (spec.fields[role] !== field) errors.push("known_role_mismatch:"+role);
  }
  const f=spec.fields;
  if (contract.grain === contract.record_grain && f.subject_key!==f.record_key) errors.push("record_subject_key_mismatch");
  if (contract.grain !== contract.record_grain && f.subject_key===f.record_key) errors.push("subject_record_grain_collapsed");
  if (f.eligibility_time===f.event_time) errors.push("eligibility_event_role_collapsed");
  if (contract.mode==="adjudicated_positive" && f.event_time===f.adjudication_time) errors.push("event_adjudication_role_collapsed");
  if (errors.length) return failed();
  const missing_fields=[...new Set(roles.map(r=>f[r]).filter(v=>!contract.available_fields.includes(v)))].sort();
  const eligible=`eligible records where ${f.eligibility_time} < :as_of and ${f.subject_key} is non-null`;
  let outcome=`same eligible record has non-null ${f.event_time} <= :as_of`;
  let coverage_formula=null;
  let interpretation="Observed-event share; requires data and semantic verification.";
  if(contract.mode==="adjudicated_positive"){
    outcome+=`; material positive adjudication with traceable ${f.prior_baseline} and ${f.evidence_reference}, ${f.baseline_time} <= ${f.request_time} <= ${f.event_time} <= :as_of, ${f.evidence_available_time} <= ${f.adjudication_time} <= :as_of, ${f.event_time} <= ${f.adjudication_time}; no post-cutoff knowledge`;
    coverage_formula=`COUNT_DISTINCT(${f.record_key} among eligible records with valid completed positive or negative adjudication as of :as_of) / COUNT_DISTINCT(${f.record_key} among eligible records)`;
    interpretation="Confirmed positive share is a lower bound on the true share, conditional on correct positive classifications and complete eligible records. Unjudged is unknown, not negative; report record-level adjudication coverage separately.";
  }
  const formula=`COUNT_DISTINCT(${f.subject_key} among eligible records satisfying outcome) / COUNT_DISTINCT(${f.subject_key} among all eligible records)`;
  return {verdict:"STRUCTURE_PASS",data_status:missing_fields.length?"BLOCKED":"UNVERIFIED",semantic_status:"REVIEW_REQUIRED",missing_fields,canonical:{name:spec.name,grain:contract.grain,unit:"ratio_0_1",as_of:contract.as_of,eligible,outcome,formula,empty_denominator:"NULL",coverage_formula,interpretation},candidate_text:{population:spec.population,outcome:spec.outcome,decision:spec.decision,falsifier:spec.falsifier}};
}
module.exports = {compileExpiredRecordShare};
