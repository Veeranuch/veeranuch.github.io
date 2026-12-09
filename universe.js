const projectTypes = ['CRM Implementation — Automotive, Real Estate, Pharma, Oil & Gas, Cement, Construction','ERP Implementation — Manufacturing','Warehouse & JIT — Semiconductor','TMS — Retail','Process Improvement & Strategy Roadmapping — Automotive, Healthcare, Banking IT, Medical Schools','Data Management — Medical Schools, Banking RDT, Banking SSOT','Technology & Vendor Selection — Insurance, Healthcare','System Decommissioning — Automotive','Target Operating Model — Banking IT','Business Amalgamation — Insurance','Mobile Application — Banking Debt Collection','Contact Center UI Redesign & Knowledge Management — Banking'];
const labTopics = ['PM Assistant','RFP & Vendor Selection','People Intelligence','Sales Performance Toolkit','Digital Transformation Assessment','Market & Competitive Intelligence','Change Management Assistant','Security Assessment'];
const contentTopics = ['Three Kingdoms Leadership','Physical AI & Humanoid Robotics','People Work Personas'];

const universeRooms = [
  { id: 'experience', title: 'My Experience', scene: 3, topics: projectTypes },
  { id: 'lab', title: 'My Lab', scene: 4, topics: labTopics },
  { id: 'content', title: 'My Content', scene: 5, topics: contentTopics },
  { id: 'about', title: 'About Me', scene: 6 },
];
const universeGateway = document.querySelector('.gateway');
const universe = document.createElement('main');
universe.className = 'universe';
const sceneLoads = new Map();
const galleryArtwork = new Image(1670, 941);
galleryArtwork.className = 'universe-artwork';
galleryArtwork.alt = 'My Professional Universe Portfolio Gallery, with the Guide Bot and four room doors.';
galleryArtwork.fetchPriority = 'low';
galleryArtwork.src = 'MPU_Portfolio_Gallery.png';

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

function universeList(items) {
  const list = document.createElement('ul');
  items.forEach(item => {
    const row = document.createElement('li');
    row.textContent = item;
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
  const { view, panel } = showUniverseView('Portfolio Gallery');
  view.className = 'portfolio-gallery';
  panel.className = 'gallery-heading';
  const scene = document.createElement('div');
  scene.className = 'lobby-scene';
  const links = document.createElement('nav');
  links.className = 'room-links';
  links.setAttribute('aria-label', 'Portfolio Gallery rooms');

  universeRooms.forEach(room => {
    const link = document.createElement('a');
    link.className = 'room-link';
    link.href = '#' + room.id;
    const label = document.createElement('span');
    label.textContent = room.title;
    link.append(label);
    links.append(link);
  });

  scene.append(galleryArtwork, links);
  view.append(scene);
  galleryArtwork.decode().then(() => {
    scene.classList.add('artwork-ready');
  }, () => {
    galleryArtwork.hidden = true;
  });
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
  lobbyUnlocked = true;
  history.replaceState(null, '', location.pathname + location.search);
  showLobby();
}

if (universeGateway.dataset.state === 'open') enterUniverse();
else universeGateway.addEventListener('gateway-open', enterUniverse, { once: true });
