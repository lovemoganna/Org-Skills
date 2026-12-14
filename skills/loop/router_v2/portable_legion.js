// Load this module and its two sibling engines from one trusted revision.
const {createHash} = require("node:crypto");
const {legionHost} = require("./legion_host");
const {naturalHost} = require("./natural_host");

function portableLegion({
  tools = {}, catalog = [], select, analyze, verify, readSkill, capabilityInfo,
  checkpoint, approvedAdapters, authorizeWrite, verifyWrite, governance, readBatchSize
}) {
  if (typeof select !== "function") throw Error("host must provide a selector");
  if (!Array.isArray(catalog)) throw Error("host must provide a Skill catalog array");
  if (catalog.length && (typeof readSkill !== "function" || typeof analyze !== "function"))
    throw Error("host must provide Skill loading and analysis callbacks");

  const pinnedCatalog = catalog.map(item => {
    if (!/^[a-f0-9]{64}$/.test(item?.source_sha256 ?? ""))
      throw Error("Skill catalog requires SHA-256 pins");
    return Object.freeze({...item});
  });
  const loadPinnedSkill = async pin => {
    const instructions = await readSkill(pin);
    if (typeof instructions !== "string" ||
        createHash("sha256").update(instructions, "utf8").digest("hex") !== pin.source_sha256)
      throw Error("Skill changed since selection: " + pin.path);
    return instructions;
  };

  const engine = legionHost(tools,{checkpoint,approvedAdapters,authorizeWrite,verifyWrite,readBatchSize});
  return naturalHost(engine,{
    catalog:pinnedCatalog, select, analyze, verify, readSkill:loadPinnedSkill, capabilityInfo, governance
  });
}

module.exports = {portableLegion};
