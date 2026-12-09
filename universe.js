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
  view.classList.add('mpu-room-v3');
  const style = document.createElement('style');
  style.textContent = `
    .mpu-room-v3 { min-height:100svh; width:100%; padding:clamp(16px,4vw,64px); color:#eefaff; background:radial-gradient(ellipse at 50% 0%,#185d91,#071d38 60%,#04101e); }
    .mpu-room-v3 .universe-panel { max-width:1100px; margin:auto; }
    .mpu-room-v3 h1 { color:#ffe2a0; font-size:clamp(32px,5vw,64px); }
    .mpu-room-v3 .room-grid { display:grid; grid-template-columns:repeat(auto-fit,minmax(min(100%,240px),1fr)); gap:20px; margin:32px auto; max-width:1100px; }
    .mpu-room-v3 .room-card { text-align:left; padding:28px; min-height:150px; border:1px solid #e7bf71; border-radius:18px; color:#fff; background:linear-gradient(145deg,#164e79,#081c35); box-shadow:0 0 24px #38bdf833,inset 0 0 18px #38bdf822; cursor:pointer; font:inherit; }
    .mpu-room-v3 .room-card strong { display:block; font-size:24px; color:#ffe2a0; margin-bottom:12px; }
    .mpu-room-v3 button:focus-visible { outline:3px solid #8deaff; outline-offset:4px; }
    .mpu-room-v3 .room-detail { max-width:1100px; margin:auto; padding:20px; border:1px solid #6bbce0; border-radius:16px; background:#081c35; }
    .mpu-room-v3 .room-detail li { padding:8px 0; }
  `;
  view.prepend(style);
  panel.append(universeButton('Back to Portfolio Gallery', () => {
    history.pushState(null, '', location.pathname + location.search);
    showLobby().querySelector('[href="#' + room.id + '"]').focus();
  }));
  const grid = document.createElement('div');
  grid.className = 'room-grid';
  const detail = document.createElement('section');
  detail.className = 'room-detail';
  detail.hidden = true;
  const groups = {
    experience: [
      ['Explore by Industry','Browse professional experience by industry.',['Banking','Insurance','Healthcare','Medical Schools','Pharma','Manufacturing','Automotive','Semiconductor','Construction','Real Estate','Oil and Gas','Retail']],
      ['Explore by Project Type','Browse professional experience by solution domain.',projectTypes]
    ],
    lab: [
      ['Solutions','Practical solution concepts and prototypes.',labTopics],
      ['Challenges & Hackathons','Innovation challenges and competitions.', ['Atlassian Codegeist','ABS Business Open','Global Innovation Grand Challenge','KPMG Cybersecurity Challenge']],
      ['Games & Simulations','Interactive learning concepts.', ['Three Kingdoms Strategy Lab','Dream Cat Workplace Story','Project Warroom Simulation']]
    ],
    content: [['Leadership & Strategy','Explore leadership concepts.',[contentTopics[0]]],['Technology & Innovation','Explore emerging technology.',[contentTopics[1]]],['People Management','Explore workplace behavior.',[contentTopics[2]]]],
    about: [['Professional Experience','Project management and transformation.', ['PMP Certified','Project Management','Business Analysis','Digital Transformation']],['Core Competencies','Professional capabilities.', ['Project Governance','Stakeholder Management','Process Improvement','Risk Management','Change Management']],['Tools & Technology','Professional toolkit.', ['Microsoft Project','Smartsheet','Confluence','Asana','Miro','Microsoft Visio','Azure DevOps','SQL','Salesforce','GitHub','Figma']]]
  };
  for (const [title, description, items] of groups[room.id] || []) {
    const button = document.createElement('button');
    button.type = 'button';
    button.className = 'room-card';
    const heading = document.createElement('strong');
    heading.textContent = title;
    button.append(heading, document.createTextNode(description));
    button.addEventListener('click', () => {
      const h = document.createElement('h2');
      h.textContent = title;
      h.tabIndex = -1;
      detail.replaceChildren(h, universeList(items));
      detail.hidden = false;
      h.focus();
    });
    grid.append(button);
  }
  view.append(grid, detail);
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
