const projectTypes = ['CRM Implementation — Automotive, Real Estate, Pharma, Oil & Gas, Cement, Construction','ERP Implementation — Manufacturing','Warehouse & JIT — Semiconductor','TMS — Retail','Process Improvement & Strategy Roadmapping — Automotive, Healthcare, Banking IT, Medical Schools','Data Management — Medical Schools, Banking RDT, Banking SSOT','Technology & Vendor Selection — Insurance, Healthcare','System Decommissioning — Automotive','Target Operating Model — Banking IT','Business Amalgamation — Insurance','Mobile Application — Banking Debt Collection','Contact Center UI Redesign & Knowledge Management — Banking'];
const labTopics = ['PM Assistant','RFP & Vendor Selection','People Intelligence','Sales Performance Toolkit','Digital Transformation Assessment','Market & Competitive Intelligence','Change Management Assistant','Security Assessment'];
const contentTopics = ['Three Kingdoms Leadership','Physical AI & Humanoid Robotics','People Work Personas'];

const universeRooms = [
  { id: 'experience', title: 'My Experience', scene: 3, left: '13%', topics: projectTypes },
  { id: 'lab', title: 'My Lab', scene: 4, left: '33%', topics: labTopics },
  { id: 'content', title: 'My Content', scene: 5, left: '53%', topics: contentTopics },
  { id: 'about', title: 'About Me', scene: 6, left: '72%' },
];
const universeGateway = document.querySelector('.gateway');
const universe = document.createElement('main');
universe.className = 'universe';
const sceneLoads = new Map();

function loadUniverseScene(index) {
  if (!sceneLoads.has(index)) {
    const script = document.createElement('script');
    script.src = 'scene-' + index + '.js';
    const ready = new Promise((resolve, reject) => {
      script.addEventListener('load', () => resolve(window.sceneAssets[index]), { once: true });
      script.addEventListener('error', () => reject(new Error('Artwork unavailable')), { once: true });
    });
    sceneLoads.set(index, ready);
    document.head.append(script);
  }
  return sceneLoads.get(index);
}

function showUniverseView(title) {
  const view = document.createElement('section');
  view.className = 'universe-view';
  const panel = document.createElement('div');
  panel.className = 'universe-panel';
  const heading = document.createElement('h1');
  heading.textContent = title;
  heading.tabIndex = -1;
  panel.append(heading);
  view.append(panel);
  universe.replaceChildren(view);
  window.scrollTo(0, 0);
  heading.focus({ preventScroll: true });
  return { view, panel };
}

function universeButton(label, activate) {
  const button = document.createElement('button');
  button.type = 'button';
  button.textContent = label;
  button.addEventListener('click', activate);
  return button;
}

function universeList(items, animate = false) {
  const list = document.createElement('ul');
  if (animate) list.className = 'project-types';
  items.forEach((item, index) => {
    const row = document.createElement('li');
    row.textContent = item;
    if (animate) row.style.animationDelay = (index * 55) + 'ms';
    list.append(row);
  });
  return list;
}

function universeArtwork(index, description) {
  const image = new Image(...(index === 6 ? [1024, 1536] : [1650, 929]));
  image.className = 'universe-artwork';
  image.alt = description;
  const container = document.createElement('div');
  const unavailable = document.createElement('p');
  unavailable.hidden = true;
  unavailable.textContent = 'The illustration could not load.';
  container.append(image, unavailable);
  const ready = loadUniverseScene(index).then(source => {
    image.src = source;
    return image.decode();
  }).then(() => true, () => {
    image.hidden = true;
    unavailable.hidden = false;
    return false;
  });
  return { container, ready };
}

function showLobby() {
  const { view } = showUniverseView('Universe Lobby');
  const { container, ready } = universeArtwork(2, 'The illustrated Universe Lobby with four room entrances and the Guide Bot.');
  container.className = 'lobby-scene';
  const links = document.createElement('nav');
  links.className = 'room-links';
  links.setAttribute('aria-label', 'Universe rooms');
  universeRooms.forEach(room => {
    const link = document.createElement('a');
    link.className = 'room-link';
    link.href = '#' + room.id;
    link.style.setProperty('--room-left', room.left);
    const label = document.createElement('span');
    label.textContent = room.title;
    link.append(label);
    links.append(link);
  });
  container.append(links);
  view.append(container);
  ready.then(loaded => container.classList.toggle('artwork-ready', loaded));
  return links;
}

function showUniverseRoom(room) {
  const { view, panel } = showUniverseView(room.title);
  panel.append(universeButton('Back to Universe Lobby', () => {
    history.pushState(null, '', location.pathname + location.search);
    showLobby().querySelector('[href="#' + room.id + '"]').focus();
  }));
  const { container } = universeArtwork(room.scene, room.title + ' illustrated scene');
  container.className = room.scene === 6 ? 'room-artwork profile-artwork' : 'room-artwork';
  view.append(container);
  if (room.topics) {
    const topics = document.createElement('div');
    topics.className = 'universe-panel';
    topics.append(universeList(room.topics));
    view.append(topics);
  }
}

let lobbyUnlocked = false;
function showUniverseRoute() {
  if (!lobbyUnlocked) return;
  const room = universeRooms.find(item => location.hash === '#' + item.id);
  if (room) showUniverseRoom(room);
  else showLobby();
}

window.addEventListener('hashchange', showUniverseRoute);

async function enterUniverse() {
  // Wait for the approved gateway glow before revealing the next scene.
  await Promise.allSettled(universeGateway.getAnimations({ subtree: true }).map(animation => animation.finished));
  document.querySelector('.stage').hidden = true;
  document.body.classList.add('in-universe');
  document.body.append(universe);
  loadUniverseScene(2).catch(() => {});
  const { view, panel } = showUniverseView('Project Types');
  view.classList.add('cinematic-showcase');
  const display = document.createElement('div');
  display.className = 'cinematic-title';
  display.setAttribute('aria-live', 'off');
  const counter = document.createElement('p');
  counter.className = 'cinematic-counter';
  const proceed = universeButton('Skip to Universe Lobby', finish);
  panel.append(display, counter, proceed);
  let timer;
  let index = 0;
  function finish() {
    clearTimeout(timer);
    if (lobbyUnlocked) return;
    lobbyUnlocked = true;
    history.replaceState(null, '', location.pathname + location.search);
    showLobby();
  }
  function next() {
    if (index >= projectTypes.length) return finish();
    const [title, ...details] = projectTypes[index].split(' — ');
    const item = document.createElement('div');
    item.className = 'cinematic-item';
    const name = document.createElement('h2');
    name.textContent = title;
    const detail = document.createElement('p');
    detail.textContent = details.join(' — ');
    item.append(name, detail);
    display.replaceChildren(item);
    counter.textContent = String(++index).padStart(2, '0') + ' / ' + projectTypes.length;
    timer = setTimeout(next, 2200);
  }
  if (matchMedia('(prefers-reduced-motion: reduce)').matches) {
    display.append(universeList(projectTypes));
    proceed.textContent = 'Enter the Universe Lobby';
  } else next();
}

if (universeGateway.dataset.state === 'open') enterUniverse();
else universeGateway.addEventListener('gateway-open', enterUniverse, { once: true });
