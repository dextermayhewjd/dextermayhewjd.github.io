// Exercise the rendered reader so missing links cannot be hidden by a valid Markdown anchor.
async function verifySourceReadingFlow() {
  function check(condition, explanation) {
    if (!condition) throw new Error(explanation);
  }
  const reader = document.querySelector('.step-reader');
  const scope = reader.querySelector('.step-context');
  const middle = reader.querySelector('[data-call-tree]');
  const cards = reader.querySelector('.step-card');
  const scopeRows = scope.querySelectorAll('.scope-overview li[aria-current="step"]');
  check(scopeRows.length === 1, 'Expected a single active scope stage');
  check(scope.offsetWidth && middle.offsetWidth && !cards.offsetWidth, 'Initial desktop layout');
  const picker = document.querySelector('.post-header .reading-step-picker');
  const activeStep = picker.querySelector('a[aria-current="page"]');
  check(activeStep?.pathname === location.pathname, 'Step picker selected the wrong page');
  const trigger = picker.querySelector('summary');
  const controls = picker.previousElementSibling;
  check(controls.matches('.reading-pane-controls'), 'Missing pane controls beside the step picker');
  const pathLinks = controls.previousElementSibling.querySelectorAll('a');
  check(pathLinks.length === 2 && pathLinks[0].textContent.trim() === '项目' && pathLinks[0].pathname === '/projects/' &&
    pathLinks[1].pathname === new URL('../', location.href).pathname, 'Missing reading directory beside the step picker');
  check(trigger.textContent.trim() === location.pathname.match(/step-(\d+)\/$/)[1], 'Wrong step number');
  check(picker.nextElementSibling?.matches('.post-title') && picker.nextElementSibling.textContent.trimStart().startsWith('·'), 'Number must appear once before the title');
  trigger.click();
  check(picker.open && picker.querySelector('nav').offsetWidth, 'Step list did not open');
  trigger.dispatchEvent(new KeyboardEvent('keydown', {key: 'Escape', bubbles: true}));
  check(!picker.open && document.activeElement === trigger, 'Escape did not close the step list');
  const scopeToggle = controls.querySelector('[aria-controls="reading-pane-scope"]');
  const flowToggle = controls.querySelector('[aria-controls="reading-pane-flow"]');
  const cardToggle = controls.querySelector('[aria-controls="reading-pane-card"]');
  const dividers = () => [...reader.querySelectorAll('[role="separator"]')].filter(node => node.offsetWidth);
  check(dividers().length === 1 && cardToggle.getAttribute('aria-pressed') === 'false', 'Incorrect two-pane controls');
  const initialWidth = scope.offsetWidth;
  dividers()[0].dispatchEvent(new KeyboardEvent('keydown', {key: 'ArrowRight'}));
  check(Math.abs(scope.offsetWidth - initialWidth - 32) <= 1, 'Arrow key did not resize the divider');
  scopeToggle.click();
  check(!scope.offsetWidth && flowToggle.disabled && !dividers().length, 'Last visible pane must stay open');
  scopeToggle.click();
  check(Math.abs(scope.offsetWidth - initialWidth - 32) <= 1, 'Lost width after reopening Scope');
  dividers()[0].dispatchEvent(new KeyboardEvent('keydown', {key: 'ArrowLeft'}));
  const depth = scope.querySelector('select');
  for (const value of ['2', '3', 'full', '1']) {
    depth.value = value;
    depth.dispatchEvent(new Event('change'));
    check(depth.value === value && middle.offsetWidth, 'Missing scope level ' + value);
    if (value === '2' || value === '3') {
      check(scope.querySelector('[data-scope-section="' + value + '"]').offsetWidth, 'Hidden Scope 3.' + value);
    }
  }
  const order = scopeRows[0].querySelector('.scope-reading-order');
  order.open = true;
  await new Promise(resolve => setTimeout(resolve, 20));
  const entries = [...order.querySelectorAll('.outline-entry > a')];
  check(entries.length > 0 && cards.offsetWidth, 'Opening reading order must open a card');

  function follow(link) {
    link.click();
    const target = document.getElementById(link.hash.slice(1));
    const card = target?.closest('.step-card > details');
    check(card?.open && !card.hidden && location.hash === link.hash, 'Wrong target for ' + link.textContent);
    check(scope.offsetWidth && middle.offsetWidth && cards.offsetWidth, 'Missing pane for ' + link.hash);
    check(cards.getBoundingClientRect().left >= middle.getBoundingClientRect().right - 1, 'Overlapping panes');
    return card;
  }

  const links = [...middle.querySelectorAll('a')];
  const local = links.filter(a => a.getAttribute('href').startsWith('#card-'));
  check(local.length === links.length, 'Only links to this step’s cards belong in its task flow');
  const calls = new Set();
  const terms = new Set();
  const rows = [...middle.querySelectorAll('.tree-row')];
  check(local.length && rows.length, 'Missing structured tree or local card links');
  for (const row of rows) {
    const label = row.querySelector('span:nth-child(2)');
    for (const word of label.textContent.match(/[A-Za-z_]\w*(?:\.\w+)*/g) || []) terms.add(word);
    for (const match of label.textContent.matchAll(/\b([a-zA-Z_]\w*(?:\.[a-zA-Z_]\w*)*)\s*\(/g)) {
      calls.add(match[1]);
    }
    for (const node of label.childNodes) {
      if (node.nodeType !== Node.TEXT_NODE) continue;
      const bareCall = node.textContent.match(/\b([a-zA-Z_]\w*(?:\.[a-zA-Z_]\w*)*)\s*\(/);
      check(!bareCall, 'Unlinked call ' + bareCall?.[1] + ' in ' + label.textContent);
    }
  }
  for (const entry of entries) {
    follow(entry);
    check(local.some(a => a.hash === entry.hash && a.getAttribute('aria-current') === 'true'),
      'Reading order did not select a corresponding tree entry for ' + entry.hash);
  }
  for (const link of local) {
    follow(link);
    check(link.getAttribute('aria-current') === 'true', 'Selection lost for ' + link.textContent);
  }
  const available = new Set(links.map(link => link.textContent));
  for (const label of Object.keys(JSON.parse(middle.dataset.callLinks || '{}'))) {
    check(available.has(label), 'Unused or unrecognized function spelling ' + label);
  }
  const allCards = [...cards.querySelectorAll(':scope > details')];
  const navTargets = [...order.querySelectorAll('a[href^="#card-"]')];
  for (const card of allCards) {
    const entry = navTargets.find(a => document.getElementById(a.hash.slice(1))?.closest('.step-card > details') === card);
    check(entry, 'Unreachable card ' + card.querySelector('summary').id);
    const closed = entry.closest('details:not([open])');
    if (closed) closed.open = true;
    follow(entry);
  }
  const lastCard = cards.querySelector('details[open]:not([hidden]) > summary').id;
  check(dividers().length === 2, 'Missing second divider when a card is open');
  flowToggle.click();
  check(!middle.offsetWidth && dividers().length === 1 && dividers()[0].getAttribute('aria-label').includes('函数卡'), 'Divider did not follow the visible neighbors');
  cardToggle.click();
  cardToggle.click();
  check(cards.querySelector('details[open]:not([hidden]) > summary').id === lastCard, 'Reopening a card lost the selected function');
  flowToggle.click();
  cards.querySelector('.step-return').click();
  check(!cards.offsetWidth && depth.value === '1', 'Closing card lost reading position');
  check(document.documentElement.scrollWidth <= innerWidth, 'Horizontal overflow');
  return {
    rows: rows.length, cards: allCards.length, calls: [...calls], terms: [...terms],
    links: local.map(link => ({
      label: link.textContent,
      card: document.getElementById(link.hash.slice(1)).closest('.step-card > details').querySelector('summary').textContent,
    })),
  };
}
