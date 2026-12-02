// Load these functions from byte-verified files at the same trusted Git revision.
function webLegion({ legionHost, naturalHost }, { tools, approvedAdapters, select, verify, capabilityInfo }) {
  if (typeof legionHost !== 'function' || typeof naturalHost !== 'function')
    throw Error('Trusted Legion core is required');
  if (typeof select !== 'function' || typeof verify !== 'function')
    throw Error('The web host must supply selection and independent verification');
  if (!approvedAdapters || !Object.keys(approvedAdapters).length)
    throw Error('The web host must explicitly allow read-only adapters');

  const allowedTools = Object.create(null);
  for (const adapter of Object.values(approvedAdapters)) {
    if (adapter?.effect !== 'read' || !Array.isArray(adapter.names) || !adapter.names.length)
      throw Error('The web entry accepts only read adapters');
    for (const name of adapter.names) {
      if (!Object.hasOwn(tools, name) || typeof tools[name] !== 'function')
        throw Error(`Missing trusted read adapter: ${name}`);
      allowedTools[name] = tools[name];
    }
  }

  const engine = legionHost(Object.freeze(allowedTools), { approvedAdapters });
  const selected = async request => {
    const plan = await select(request);
    if (Array.isArray(plan?.actions) && plan.actions.some(step =>
      step?.kind !== 'tool' || !Object.hasOwn(approvedAdapters, step.target)))
      throw Error('The selected step is outside the web read scope');
    return plan;
  };
  return naturalHost(engine, { catalog: [], select: selected, verify, capabilityInfo });
}

if (typeof module !== 'undefined') module.exports = { webLegion };
