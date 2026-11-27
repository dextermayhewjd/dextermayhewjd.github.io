(() => {
  const stepPicker = document.querySelector('.reading-step-picker');
  if (stepPicker) {
    const title = stepPicker.closest('.post-single')?.querySelector('.post-header .post-title');
    if (title) {
      const row = document.createElement('div');
      row.className = 'reading-step-title';
      const breadcrumbs = title.parentElement.querySelector('.breadcrumbs');
      if (breadcrumbs) {
        const readingRoot = Array.from(breadcrumbs.querySelectorAll('a')).at(-2);
        if (readingRoot) {
          while (breadcrumbs.firstElementChild !== readingRoot) breadcrumbs.firstElementChild.remove();
        }
        row.append(breadcrumbs);
      }
      const number = stepPicker.dataset.stepNumber;
      const text = title.firstChild;
      if (text?.nodeType === Node.TEXT_NODE && text.data.trimStart().startsWith(number + ' ·')) {
        text.data = text.data.trimStart().slice(number.length).trimStart();
      }
      title.before(row);
      row.append(stepPicker, title);
    }
    stepPicker.addEventListener('toggle', () => {
      if (stepPicker.open) stepPicker.querySelector('[aria-current="page"]')?.scrollIntoView({block: 'nearest'});
    });
    document.addEventListener('click', event => {
      if (stepPicker.open && !stepPicker.contains(event.target)) stepPicker.open = false;
    });
    document.addEventListener('keydown', event => {
      if (event.key === 'Escape' && stepPicker.open) {
        stepPicker.open = false;
        stepPicker.querySelector('summary').focus();
      }
    });
  }
  const content = document.querySelector('.post-content');
  const headings = content?.querySelectorAll(':scope > h2');
  if (headings?.length !== 2) return;
  const [scopeHeading, cardHeading] = headings;
  const cards = new Map(Array.from(content.querySelectorAll('details > summary[id^="card-"]'),
    summary => [summary.id, summary.parentElement]));
  if (!cards.size && !content.querySelector('[data-source-tree]')) return;

  const reader = document.createElement('div');
  reader.className = 'step-reader';
  const left = document.createElement('section');
  left.className = 'step-scope';
  left.setAttribute('aria-label', '阅读骨架');
  const right = document.createElement('section');
  right.className = 'step-card';
  right.setAttribute('aria-label', '当前短期卡片');
  const scope = document.createElement('div');
  const nav = document.createElement('nav');
  nav.setAttribute('aria-label', '函数阅读顺序');
  const button = label => {
    const element = document.createElement('button');
    element.type = 'button';
    element.textContent = label;
    return element;
  };
  const order = button('阅读顺序');
  const full = button('完整 Scope');
  const back = button('← 返回阅读位置');
  back.className = 'step-return';
  reader.append(left, right);
  content.insertBefore(reader, scopeHeading);
  while (reader.nextSibling && reader.nextSibling !== cardHeading) scope.append(reader.nextSibling);
  left.append(order, full, nav, scope);
  right.append(back, cardHeading, ...cards.values());

  const map = scope.querySelector('[data-step-map]');
  const context = scope.querySelector('.step-context');
  const outlineMarker = scope.querySelector('[data-reading-outline]');
  const table = outlineMarker?.nextElementSibling;
  const markedOutline = table?.matches('table') ? table : table?.querySelector('table');
  const tables = Array.from(scope.querySelectorAll('table'));
  const outlines = markedOutline ? [markedOutline] : (context?.dataset.orderTables || '')
    .split(',').filter(Boolean).map(index => tables[Number(index)]);
  const outline = outlines[0];
  const positionLinks = new Map();
  const readingNumber = title => title.trim().match(/^(?:[①-⑳]|\[\d+[a-z]?\])/)?.[0];
  let firstCard;
  if (outline) {
    nav.classList.add('scope-outline');
    const readingNote = scope.querySelector('[data-reading-note]');
    if (readingNote) nav.append(readingNote.cloneNode(true));
    const skeleton = outlineMarker && Array.from(scope.querySelectorAll('pre')).filter(pre =>
      pre.compareDocumentPosition(outlineMarker) & Node.DOCUMENT_POSITION_FOLLOWING).pop();
    if (skeleton && !scope.querySelector('[data-call-tree]')) {
      const fold = document.createElement('details');
      const title = document.createElement('summary');
      title.textContent = '本步调用骨架';
      fold.append(title, skeleton.cloneNode(true));
      nav.append(fold);
    }
    const auxWrapper = scope.querySelector('[data-aux-outline]')?.nextElementSibling;
    const auxiliary = auxWrapper?.matches('table') ? auxWrapper : auxWrapper?.querySelector('table');
    for (const row of outlines.flatMap(table => Array.from(table.tBodies[0].rows))) {
      const labels = Array.from(row.closest('table').rows[0].cells, cell => cell.textContent);
      const entry = document.createElement('section');
      const headline = document.createElement('div');
      headline.className = 'outline-entry';
      headline.innerHTML = row.cells[0].innerHTML;
      const primary = row.querySelector('a[href^="#card-"]');
      const number = context?.hasAttribute('data-reading-positions') && readingNumber(row.cells[0].textContent);
      const destination = primary || (number && row.cells[1].querySelector('a[href]'));
      if (number && destination) positionLinks.set(number, destination);
      if (!primary && markedOutline) continue;
      if (primary && !headline.querySelector('a')) {
        const link = document.createElement('a');
        link.href = primary.getAttribute('href');
        link.append(...headline.childNodes);
        headline.append(link);
      }
      firstCard ||= primary?.hash.slice(1);
      const fields = document.createElement('dl');
      for (let i = 1; i < row.cells.length; i++) {
        const term = document.createElement('dt');
        term.textContent = labels[i];
        const value = document.createElement('dd');
        value.innerHTML = row.cells[i].innerHTML;
        fields.append(term, value);
      }
      for (const extra of auxiliary?.tBodies[0].rows || []) {
        if (!extra.cells[0].textContent.startsWith('第 ' + (row.sectionRowIndex + 1) + ' 项')) continue;
        const term = document.createElement('dt');
        term.textContent = extra.cells[0].textContent;
        const value = document.createElement('dd');
        value.innerHTML = extra.cells[1].innerHTML + ' · ' + extra.cells[2].innerHTML;
        fields.append(term, value);
      }
      if (context) {
        const link = document.createElement(destination ? 'a' : 'span');
        if (destination) link.href = destination.getAttribute('href');
        const label = row.cells[0].textContent.trim();
        link.textContent = markedOutline
          ? (row.sectionRowIndex + 1) + '. ' + (row.cells[0].contains(primary) ? primary.textContent : label.replace(/^\d+\.\s*/, ''))
          : label;
        if (!primary) entry.classList.add('source-only');
        const hint = document.createElement('details');
        hint.className = 'outline-hint';
        const hintLabel = document.createElement('summary');
        hintLabel.textContent = '阅读提示';
        hint.append(hintLabel, ...headline.childNodes, fields);
        headline.append(link);
        entry.append(headline, hint);
      } else {
        entry.append(headline, fields);
      }
      nav.append(entry);
    }
  } else if (map) {
    nav.append(map);
  } else {
    const seen = new Set();
    const list = document.createElement('ol');
    nav.append(list);
    function addLink(href, name, context) {
      const li = document.createElement('li');
      const a = document.createElement('a');
      a.href = href;
      a.textContent = name;
      if (context && context !== name) {
        const label = document.createElement('span');
        label.textContent = context;
        a.prepend(label);
      }
      li.append(a);
      list.append(li);
    }
    const tableLinks = Array.from(scope.querySelectorAll('tr a[href*="#card-"]'));
    for (const a of tableLinks) {
      const cell = a.closest('tr').cells[0];
      const context = cell.contains(a) ? '' : cell.textContent.trim();
      addLink(a.getAttribute('href'), a.textContent.trim(), context);
      seen.add(a.getAttribute('href'));
    }
    for (const a of scope.querySelectorAll('a[href*="#card-"]')) {
      const href = a.getAttribute('href');
      if (!seen.has(href)) addLink(href, a.textContent.trim());
      seen.add(href);
    }
    for (const [id, card] of cards) {
      if (!seen.has('#' + id)) addLink('#' + id, card.querySelector('summary').textContent);
    }
  }
  const tree = scope.querySelector('[data-call-tree]');
  const generic = tree?.hasAttribute('data-source-tree');
  if (context && outline) {
    const indexed = new Set(Array.from(nav.querySelectorAll('a[href^="#card-"]'), a =>
      document.getElementById(a.hash.slice(1))?.closest('details')));
    const more = document.createElement('details');
    const heading = document.createElement('summary');
    heading.textContent = '本步其他函数卡';
    more.append(heading);
    for (const [id, card] of cards) {
      if (indexed.has(card)) continue;
      const a = document.createElement('a');
      a.href = '#' + id;
      a.textContent = card.querySelector('summary').textContent;
      more.append(a);
    }
    if (more.children.length > 1) nav.append(more);
  }
  if (context) reader.prepend(context);
  const treeButton = tree && button('调用骨架');
  if (tree) {
    const symbols = {
      'BaseAdapter._run_turn': 'baseadapter-_run_turn',
      'request.json': 'baseadapter-_run_turn',
      'trace_span': 'trace_span',
      'self._translate': 'baseadapter-_translate',
      '_session_prompt_ids': '_session_prompt_ids',
      '_render_token_ids': '_render_token_ids',
      'apply_chat_template': 'pretrainedtokenizerbase-apply_chat_template',
      'call_sglang_generate': 'call_sglang_generate',
      'tok.decode': 'pretrainedtokenizerbase-decode',
      'parse_model_output': 'parse_model_output',
      'self._build_reply': 'baseadapter-_build_reply',
      'turn.ill_formed': 'baseadapter-_run_turn-prep',
      'self._respond': 'baseadapter-_respond',
      '_render_response': '_render_response',
      'web.json_response': 'json_response',
      '_render_stream': '_render_stream',
      'self.manager.record_turn': 'trajectorymanager-record_turn',
      'PromptPrefix': 'promptprefix',
      'return response': 'baseadapter-_run_turn'
    };
    const pattern = new RegExp('(' + Object.keys(symbols).map(key => key.replaceAll('.', '\\.')).join('|') + ')');
    const names = new Map(Array.from(cards, ([id, card]) => [card.querySelector('summary').textContent.trim(), id]));
    for (const alias of (tree.dataset.cardAliases || '').split(',').filter(Boolean)) {
      const [spelling, name] = alias.split('=');
      if (names.has(name)) names.set(spelling, names.get(name));
      else if (name?.startsWith('card-') && document.getElementById(name)?.closest('.step-card > details')) {
        names.set(spelling, name);
      }
    }
    for (const [label, href] of Object.entries(JSON.parse(tree.dataset.callLinks || '{}'))) {
      names.set(label, href.slice(1));
    }
    function appendCalls(element, label) {
      const parts = label.split(generic ? /([A-Za-z_]\w*(?:\.[A-Za-z_]\w*)*)/ : pattern);
      for (const part of parts) {
        const id = generic ? names.get(part) : Object.hasOwn(symbols, part) && 'card-' + symbols[part];
        if (!id) { element.append(part); continue; }
        const a = document.createElement('a');
        a.href = '#' + id;
        a.textContent = part;
        element.append(a);
      }
    }
    for (const pre of tree.querySelectorAll('pre')) {
      const source = pre.textContent;
      // Python snippets and sequence diagrams retain their original notation.
      if (pre.closest('[data-scope-trees]') || (generic && !/^[ │]*[├└]─/m.test(source))) {
        pre.replaceChildren();
        appendCalls(pre, source);
        continue;
      }
      const lines = document.createDocumentFragment();
      const hasExplanations = pre.closest('[data-flow-columns]');
      for (const line of source.split('\n')) {
        if (!line.replace(/[│ ]/g, '')) continue;
        const [, branch, body] = line.match(/^([ │├└─]*)(.*)$/);
        const [call, explanation] = hasExplanations ? body.split(/ {2,}/, 2) : [body];
        const [, label, location] = call.match(/^(.*?)(?: {2,}((?:调用[：:]\s*\d+[；;]\s*)?(?:[\w./-]+\.py(?::\d+(?:[–-]\d+)?)?|\d+(?:[–-]\d+)?(?:\s*→\s*\d+(?:[–-]\d+)?)?)))?$/);
        const row = document.createElement('div');
        row.className = 'tree-row';
        const indent = document.createElement('span');
        indent.className = 'tree-indent';
        indent.setAttribute('aria-hidden', 'true');
        indent.textContent = branch;
        const code = document.createElement('span');
        appendCalls(code, label);
        row.append(indent, code);
        if (explanation) {
          const note = document.createElement('span');
          note.className = 'tree-explanation';
          note.textContent = explanation;
          row.append(note);
        } else if (location) {
          const number = document.createElement('small');
          number.title = location;
          number.textContent = location.replace(/(?:[\w.-]+\/)+(?=[\w.-]+\.py)/g, '');
          row.append(number);
        } else row.classList.add('tree-note');
        lines.append(row);
      }
      pre.replaceWith(lines);
    }
    const inlineCalls = [
      ...tree.querySelectorAll('[data-scope-trees] :not(pre) > code, .reading-task-columns > code'),
      ...reader.querySelectorAll('.reading-handoff-trees code, .scope-columns li:is([aria-current="step"], [data-related-stage]) > code'),
    ];
    for (const code of inlineCalls) {
      const source = code.textContent;
      code.replaceChildren();
      appendCalls(code, source);
    }
    if (positionLinks.size) {
      // Each numbered stop uses the destination of its row in the reading order.
      function positionLink(number, label) {
        const link = positionLinks.get(number).cloneNode(false);
        link.textContent = label;
        return link;
      }
      for (const label of reader.querySelectorAll('.reading-handoff-row > span:first-child')) {
        const title = label.textContent;
        const number = readingNumber(title);
        if (positionLinks.has(number)) label.replaceChildren(positionLink(number, title));
      }
      for (const marker of context.querySelectorAll('.scope-position')) {
        const numbers = marker.textContent.match(/[①-⑳]/g) || [];
        if (!numbers.length) continue;
        marker.replaceChildren();
        for (const number of numbers) {
          const link = positionLink(number, number);
          link.setAttribute('aria-label', number + ' ' + positionLinks.get(number).textContent.trim());
          marker.append(link, ' ');
        }
      }
      const entry = scope.querySelector('[data-scope-entry]');
      if (entry) context.querySelector('.scope-overview ol').before(entry.cloneNode(true));
    }
  }
  if (tree) {
    left.insertBefore(treeButton, order);
    left.insertBefore(tree, nav);
  }
  function showView(view) {
    nav.hidden = view !== 'order';
    scope.hidden = scope.parentElement === left && view !== 'full';
    if (tree) tree.hidden = view !== 'tree';
    treeButton?.setAttribute('aria-pressed', String(view === 'tree'));
    order.setAttribute('aria-pressed', String(view === 'order'));
    full.setAttribute('aria-pressed', String(view === 'full'));
    left.scrollTop = 0;
  }
  order.onclick = () => showView('order');
  full.onclick = () => showView('full');
  if (treeButton) treeButton.onclick = () => showView('tree');
  if (tree) firstCard = tree.querySelector('a[href^="#card-"]')?.hash.slice(1) || firstCard;
  showView(tree ? 'tree' : 'order');

  const desktop = window.matchMedia('(min-width: 761px)');
  let paneLayout;
  if (context && tree) {
    const overview = context.querySelector('.scope-overview');
    const depthLabel = document.createElement('label');
    depthLabel.className = 'scope-depth';
    depthLabel.append('Scope 展开层级 ');
    const depth = document.createElement('select');
    const levels = [
      ['1', '一层 · 整体骨架'], ['2', '两层 · 加上请求入口'],
      ['3', '三层 · 加上函数主线'], ['full', '完整 Scope']
    ];
    for (const [value, title] of levels) {
      if (generic && (value === '2' || value === '3')) {
        const heading = Array.from(scope.querySelectorAll('h4')).find(h => h.textContent.startsWith('3.' + value + ' '));
        if (heading) depth.add(new Option('展开至 ' + heading.textContent.replace(/#$/, '').trim(), value));
      } else depth.add(new Option(title, value));
    }
    if (context.dataset.initialDepth) depth.value = context.dataset.initialDepth;
    depthLabel.append(depth);
    depth.onchange = () => { context.dataset.depth = depth.value; };
    context.dataset.depth = depth.value;
    context.prepend(depthLabel);

    let sectionNumber;
    for (const node of scope.children) {
      if (node.matches('h2, h3')) sectionNumber = undefined;
      if (node.matches('h4') && /^3\.\d+\s/.test(node.textContent)) sectionNumber = node.textContent.match(/^3\.([123])\s/)?.[1];
      if (sectionNumber) node.dataset.scopeSection = sectionNumber;
    }
    scope.className = 'scope-source';
    const stageCode = scope.querySelector('[data-scope-section="1"] pre');
    if (stageCode && !overview.querySelector('.scope-code')) {
      const excerpt = document.createElement('details');
      const summary = document.createElement('summary');
      summary.textContent = '查看 3.1 的代码骨架';
      excerpt.append(summary, stageCode.cloneNode(true));
      overview.append(excerpt);
    }

    const readingOrder = document.createElement('details');
    readingOrder.className = 'scope-reading-order';
    const title = document.createElement('summary');
    title.textContent = '阅读顺序';
    readingOrder.append(title);
    if (cards.size) overview.querySelector('li[aria-current="step"]').append(readingOrder);
    else {
      // The overview step records the task and entry conditions without function cards.
      const intro = document.createDocumentFragment();
      for (const node of scope.children) {
        if (node.matches('h3') && node.textContent.startsWith('3.')) break;
        if (!node.matches('h2')) intro.append(node.cloneNode(true));
      }
      for (const node of intro.querySelectorAll('[id], .anchor')) {
        if (node.classList.contains('anchor')) node.remove();
        else node.removeAttribute('id');
      }
      overview.replaceChildren(intro);
      while (reader.nextElementSibling && reader.nextElementSibling.tagName !== 'SCRIPT') {
        overview.append(reader.nextElementSibling);
      }
    }
    readingOrder.addEventListener('toggle', () => {
      if (!desktop.matches || !readingOrder.open || reader.classList.contains('show-card')) return;
      const first = nav.querySelector('a[href^="#card-"]');
      if (first) first.click();
    });

    const updateViewport = () => {
      if (desktop.matches) {
        back.textContent = '收起函数卡';
        showView('tree');
        context.append(scope);
        readingOrder.append(nav);
        nav.hidden = false;
        scope.hidden = false;
        order.hidden = full.hidden = treeButton.hidden = true;
      } else {
        back.textContent = '← 返回阅读位置';
        left.append(nav, scope);
        order.hidden = full.hidden = treeButton.hidden = false;
        showView('tree');
      }
    };
    desktop.addEventListener('change', updateViewport);
    updateViewport();
  }

  const positions = new Map();
  let displayed;
  let origin;
  function select(id, focus) {
    const first = firstCard || map?.querySelector('a[href^="#card-"]')?.hash.slice(1);
    const target = document.getElementById(id || first);
    const selected = target?.closest('.step-card > details');
    const card = selected || cards.values().next().value;
    if (outline && displayed && displayed !== card) positions.set(displayed, right.scrollTop);
    for (const item of cards.values()) item.hidden = item !== card;
    card.open = true;
    reader.classList.toggle('show-card', Boolean(id && selected));
    paneLayout?.refresh();
    if (displayed !== card) right.scrollTop = outline ? positions.get(card) || 0 : 0;
    displayed = card;
    if (selected && target.tagName !== 'SUMMARY') right.scrollTop += target.getBoundingClientRect().top - right.getBoundingClientRect().top - 16;
    for (const a of reader.querySelectorAll('.step-scope a[href*="#card-"], .step-context a[href*="#card-"]')) {
      if (a.hash === '#' + (selected ? target.id : card.querySelector('summary').id) && a.pathname === location.pathname) a.setAttribute('aria-current', 'true');
      else a.removeAttribute('aria-current');
    }
    if (id && selected && tree?.querySelector('.reading-flow-branch')) {
      const call = tree.contains(origin || null) && origin.getAttribute('aria-current') === 'true'
        ? origin : tree.querySelector('a[aria-current="true"]');
      for (let fold = call?.closest('details'); fold && tree.contains(fold); fold = fold.parentElement.closest('details')) {
        fold.open = true;
      }
    }
    if (outline) {
      const links = Array.from(nav.querySelectorAll('a[aria-current]'));
      const active = links.includes(origin) ? origin : links[0];
      for (const entry of nav.querySelectorAll(':scope > section')) {
        entry.toggleAttribute('data-current-row', entry.contains(active || null));
      }
    }
    if (focus) (target || card.querySelector('summary')).focus({preventScroll: true});
  }
  reader.addEventListener('click', event => {
    const a = event.target.closest('a');
    if (!a || event.ctrlKey || event.metaKey || event.shiftKey || event.altKey ||
        a.pathname !== location.pathname || !document.getElementById(a.hash.slice(1))?.closest('.step-card > details')) return;
    event.preventDefault();
    if (left.contains(a) || context?.contains(a)) origin = a;
    if (location.hash !== a.hash) history.pushState(null, '', a.hash);
    select(a.hash.slice(1), true);
    if (context?.contains(a) && nav.contains(a)) {
      const call = tree.querySelector('a[aria-current="true"]');
      if (call) {
        const offset = call.getBoundingClientRect().top - left.getBoundingClientRect().top;
        if (offset < 0 || offset > left.clientHeight / 2) left.scrollTop += offset - left.clientHeight / 3;
      }
    }
  });
  back.onclick = () => {
    if (context && desktop.matches) {
      history.pushState(null, '', location.pathname + location.search);
      reader.classList.remove('show-card');
      paneLayout?.refresh();
      const link = origin || tree.querySelector('a') || context.querySelector('.scope-depth select');
      const closed = link.closest('details:not([open])');
      const target = closed?.querySelector('summary') || link;
      (target.offsetWidth ? target : paneLayout?.cardToggle)?.focus({preventScroll: true});
      return;
    }
    history.replaceState(null, '', location.pathname + location.search);
    if (outline) reader.classList.remove('show-card');
    else select('', false);
    (origin || nav.querySelector('[aria-current]') || order).focus({preventScroll:true});
  };
  if (context && tree) {
    paneLayout = setupPaneLayout();
  }
  if (!cards.size) return;
  window.addEventListener('hashchange', () => select(location.hash.slice(1), false));
  select(location.hash.slice(1), false);

  function setupPaneLayout() {
    const toolbar = document.createElement('div');
    toolbar.className = 'reading-pane-controls';
    toolbar.setAttribute('role', 'group');
    toolbar.setAttribute('aria-label', '显示阅读面板');
    if (stepPicker) stepPicker.before(toolbar);
    else content.closest('article')?.querySelector('.post-header')?.append(toolbar);

    const panes = [
      {id: 'scope', label: 'Scope', element: context, open: true},
      {id: 'flow', label: 'Task Flow', element: left, open: true},
    ];
    if (cards.size) panes.push({id: 'card', label: '函数卡', element: right});
    const storageKey = 'source-reading.pane-widths.v1';
    let weights = {scope: 0.2944, flow: 0.3456, card: 0.36};
    try {
      const saved = JSON.parse(localStorage.getItem(storageKey));
      if (saved && Object.keys(weights).every(id => Number.isFinite(saved[id]) && saved[id] > 0 && saved[id] < 1)) {
        weights = saved;
      }
    } catch { /* Storage may be unavailable in a private browsing context. */ }

    function saveWidths() {
      try { localStorage.setItem(storageKey, JSON.stringify(weights)); } catch { /* Keep using in-memory widths. */ }
    }

    for (const [index, pane] of panes.entries()) {
      pane.element.id = 'reading-pane-' + pane.id;
      pane.toggle = button(pane.label);
      pane.toggle.setAttribute('aria-controls', pane.element.id);
      toolbar.append(pane.toggle);
      pane.toggle.onclick = () => {
        if (pane.id === 'card') {
          if (reader.classList.contains('show-card')) {
            back.click();
            pane.toggle.focus({preventScroll: true});
          } else {
            const id = displayed.querySelector('summary').id;
            if (location.hash !== '#' + id) history.pushState(null, '', '#' + id);
            select(id, false);
          }
        } else {
          pane.open = !pane.open;
          refresh();
        }
      };
      if (index < panes.length - 1) {
        const grip = document.createElement('div');
        grip.className = 'reading-pane-divider';
        grip.tabIndex = 0;
        grip.setAttribute('role', 'separator');
        grip.setAttribute('aria-orientation', 'vertical');
        grip.setAttribute('aria-controls', pane.element.id);
        pane.element.after(grip);
        pane.grip = grip;
        installResizer(pane);
      }
    }

    function refresh() {
      const cardOpen = reader.classList.contains('show-card');
      if (!cardOpen && !panes[0].open && !panes[1].open) panes[1].open = true;
      const visible = panes.filter(pane => pane.id === 'card' ? cardOpen : pane.open);
      const totalWeight = visible.reduce((sum, pane) => sum + weights[pane.id], 0);
      const tracks = [];
      for (const pane of panes) {
        const index = visible.indexOf(pane);
        const shown = index !== -1;
        pane.element.hidden = desktop.matches && !shown;
        pane.toggle.setAttribute('aria-pressed', String(shown));
        pane.toggle.disabled = shown && visible.length === 1;
        if (shown) tracks.push('minmax(var(--reading-pane-min), ' + 100 * weights[pane.id] / totalWeight + 'fr)');
        if (!pane.grip) continue;
        pane.neighbor = shown ? visible[index + 1] : null;
        pane.grip.hidden = !desktop.matches || !pane.neighbor;
        if (pane.neighbor) {
          pane.grip.setAttribute('aria-label', '调整 ' + pane.label + ' 与 ' + pane.neighbor.label + ' 的宽度');
          tracks.push('var(--reading-divider-width)');
        }
      }
      reader.style.setProperty('--reading-tracks', tracks.join(' '));
    }

    function installResizer(pane) {
      const grip = pane.grip;
      function measure() {
        const width = pane.element.getBoundingClientRect().width;
        const total = width + pane.neighbor.element.getBoundingClientRect().width;
        const min = Math.min(parseFloat(getComputedStyle(reader).getPropertyValue('--reading-pane-min')), total / 2);
        return {width, total, min};
      }
      function startResize() {
        // A pane can hit its CSS minimum after a viewport change. Start from the
        // actual widths to keep the untouched third pane stationary during a drag.
        const visible = panes.filter(item => !item.element.hidden);
        const available = visible.reduce((sum, item) => sum + item.element.getBoundingClientRect().width, 0);
        const share = visible.reduce((sum, item) => sum + weights[item.id], 0);
        for (const item of visible) weights[item.id] = share * item.element.getBoundingClientRect().width / available;
        return {...measure(), share: weights[pane.id] + weights[pane.neighbor.id]};
      }
      function updateValue() {
        if (grip.hidden || !pane.neighbor) return;
        const {width, total, min} = measure();
        if (!total) return;
        grip.setAttribute('aria-valuemin', Math.round(100 * min / total));
        grip.setAttribute('aria-valuemax', Math.round(100 * (1 - min / total)));
        grip.setAttribute('aria-valuenow', Math.round(100 * width / total));
      }
      const observer = new ResizeObserver(updateValue);
      observer.observe(pane.element);
      // The pane to the right may change width while the one to the left stays fixed.
      observer.observe(reader);
      for (const next of panes.slice(panes.indexOf(pane) + 1)) observer.observe(next.element);
      function resize(bounds, width) {
        const clamped = Math.max(bounds.min, Math.min(width, bounds.total - bounds.min));
        weights[pane.id] = bounds.share * clamped / bounds.total;
        weights[pane.neighbor.id] = bounds.share - weights[pane.id];
        refresh();
      }

      let drag;
      grip.onpointerdown = event => {
        if (event.button !== 0 || !event.isPrimary) return;
        drag = {x: event.clientX, bounds: startResize(), neighbor: pane.neighbor};
        grip.setPointerCapture(event.pointerId);
        reader.classList.add('is-resizing');
      };
      grip.onpointermove = event => {
        if (drag && grip.hasPointerCapture(event.pointerId) && !grip.hidden && pane.neighbor === drag.neighbor) {
          resize(drag.bounds, drag.bounds.width + event.clientX - drag.x);
        }
      };
      grip.onlostpointercapture = () => {
        drag = null;
        reader.classList.remove('is-resizing');
        saveWidths();
      };
      grip.onkeydown = event => {
        if (!['ArrowLeft', 'ArrowRight', 'Home', 'End'].includes(event.key)) return;
        const bounds = startResize();
        const widths = {ArrowLeft: bounds.width - 32, ArrowRight: bounds.width + 32,
          Home: bounds.min, End: bounds.total - bounds.min};
        event.preventDefault();
        resize(bounds, widths[event.key]);
        saveWidths();
      };
    }
    desktop.addEventListener('change', refresh);
    refresh();
    return {refresh, cardToggle: panes.find(pane => pane.id === 'card')?.toggle};
  }
})();
