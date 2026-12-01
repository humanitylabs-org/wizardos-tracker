// Tracker 0.66.4 fixture (run in the real page by tests/test_0664.py): a feature opened while Goals is the open tab is
// a feature card (no goal sections; Approve / Decline and Try it for its decider); a goal card is unchanged.
(() => {
  const now = Date.now();
  takeSwitches({ locked: false, switches: [{ id: 'wizard/phone-bar-lit', name: 'Phone bar lit', on: false, kind: 'core', issues: [] }] });
  updates = { installed: '1.0.0', update_available: false, installing: false, channel: 'latest' };
  const feature = { id: 'humanitylabs-org/wizard-ux#2233', repo: 'humanitylabs-org/wizard-ux', number: 2233, title: 'Phone bar',
    url: 'https://github.com/humanitylabs-org/wizard-ux/issues/2233', group: 'show', kind: 'feature', category: 'core', can_decide: true,
    decider: 'James', labels: ['feature', 'show-and-tell'], pitch: 'Labels under every icon; the selected one is lit.', before: [], after: [],
    switch: 'wizard/phone-bar-lit', author: 'defleur-agents', created_at: new Date(now - 864e5).toISOString(), open_prs: 0 };
  onbox.set(feature.id, { at: now, key: factsKey(), v: { state: 'yes', text: 'On your Wizard ✓', fix: null, apps: [] } });
  // What GET api/issue answers (a chat link opens this first, before its tab's list is in)
  const bare = { id: feature.id, repo: feature.repo, number: 2233, title: feature.title, url: feature.url, type: 'feature', category: 'core',
    stage: 'show', state: 'open', labels: ['feature', 'show-and-tell'], author: 'defleur-agents' };
  const goal = { id: 'humanitylabs-org/wizard-os#900', repo: 'humanitylabs-org/wizard-os', number: 900, title: 'A goal', url: 'https://github.com/x',
    group: 'goals', category: 'goal', labels: ['goal'], author: 'james', opener: 'James', tasks: [], linked: [], can_status: false, status_rule: 'Only its owners' };
  const read = () => {
    const g = el('d-goal'), a = el('d-act'), t = a.querySelector('.bd-try');
    return { goalShown: !g.hidden, goalText: g.textContent, roles: el('d-roles').textContent, act: a.hidden ? '' : a.textContent,
      buttons: [...a.querySelectorAll('.bd-mini')].map(x => x.textContent), toggle: !!t, grey: !!(t && t.getAttribute('aria-disabled') === 'true'),
      coreSwitch: (t && t.dataset.switch) || '' };
  };
  const out = {};
  view = 'goals';
  openDetail(feature); out.feature_on_goals = read();
  openDetail(bare); out.bare_on_goals = read();
  openDetail(goal); out.goal_on_goals = read();
  view = 'core';
  openDetail(goal); out.goal_on_core = read();
  openDetail(feature); out.feature_on_core = read();
  WzSheet.close(el('detail'));
  return out;
})()
