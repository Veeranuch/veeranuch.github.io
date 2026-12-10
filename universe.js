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
galleryArtwork.alt = 'My Professional Universe Portfolio Gallery, with four room doors.';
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
 const {view,panel}=showUniverseView('Portfolio Gallery');
 view.className='universe-view mpu-room-v3';
 view.style.background='radial-gradient(ellipse at 50% 0%,#28658b 0%,transparent 55%),repeating-linear-gradient(90deg,transparent 0 12%,#79c9ff18 12.2% 12.5%,transparent 12.7% 25%),linear-gradient(160deg,#102e50,#071323)';
 const style=document.createElement('style');
 style.textContent='.mpu-room-v3{min-height:100svh;background:linear-gradient(145deg,#102e50,#071323);padding:clamp(20px,5vw,60px);box-sizing:border-box;color:#fff}.mpu-room-v3 h1{color:#f4d58d}.mpu-gallery-grid{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:20px;max-width:1000px;margin:24px auto}.mpu-gallery-card{display:flex;flex-direction:column;gap:12px;padding:24px;border:1px solid #b89a57;border-radius:16px;background:linear-gradient(155deg,#173d5d,#0b2038);color:#f4d58d;text-decoration:none;min-height:180px;box-sizing:border-box}.mpu-gallery-card:hover{background:#24577e}.mpu-gallery-card svg{width:100%;height:90px}.mpu-gallery-card small{color:#d1deed}';
 style.textContent += '@media(max-width:480px){.mpu-gallery-card{padding:12px;min-width:0}.mpu-gallery-grid{gap:12px}.mpu-gallery-card strong{font-size:14px}} .mpu-gallery-grid{width:100%;box-sizing:border-box}.mpu-gallery-card{min-width:0;text-align:center}';
 view.prepend(style);
 const links=document.createElement('nav');links.className='mpu-gallery-grid';links.setAttribute('aria-label','Portfolio Gallery rooms');
 const descriptions=['Professional Portfolio','Innovation & Solutions','Insights & Knowledge','Professional Profile'];
 const shapes=['M10 70V35H30V70M35 70V15H60V70M65 70V28H90V70M5 70H95','M40 10H60M45 10V35L20 70H80L55 35V10M30 55H70','M10 15H45V70H10ZM55 15H90V70H55ZM20 28H35M65 28H80','M50 12A15 15 0 1 0 50 42A15 15 0 1 0 50 12M20 75Q20 48 50 48Q80 48 80 75Z'];
 universeRooms.forEach((room,i)=>{
 const link=document.createElement('a');link.className='mpu-gallery-card';link.href='#'+room.id;
 const photo=document.createElement('div');photo.setAttribute('role','img');photo.setAttribute('aria-label',room.title+' gallery artwork');photo.style.cssText='height:auto;aspect-ratio: 1 / 1.65;max-height:260px;width: min(100%,155px);align-self:center;border-radius:10px;background-image:url(MPU_Portfolio_Gallery.png);background-repeat:no-repeat;background-size:650% auto;background-position:'+ [32,47,62,77][i]+'% 52%'; 
 const title=document.createElement('strong');title.textContent=room.title;const sub=document.createElement('small');sub.textContent=descriptions[i];link.append(photo,title,sub);links.append(link);
 });
 view.append(links);return links;
}

function showUniverseRoom(room) {
  const { view, panel } = showUniverseView(room.title);
  view.classList.add('mpu-room-v3');
  const style = document.createElement('style');
  style.textContent = '.mpu-room-v3{box-sizing:border-box;width:100%;min-height:100svh;padding:clamp(16px,4vw,48px);background:linear-gradient(145deg,#102e50,#071323);color:#fff}.mpu-room-v3 .universe-panel,.mpu-room-v3 .lite-grid,.mpu-room-v3 .lite-detail{max-width:1000px;margin:0 auto}.mpu-room-v3 h1{color:#f4d58d;font-size:clamp(28px,5vw,48px)}.lite-grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,240px),1fr));gap:16px;padding:24px 0}.lite-card{display:block;width:100%;min-height:96px;text-align:left;padding:20px;border:1px solid #b89a57;border-radius:12px;background:#143658;color:#ffe4a6;font:600 18px system-ui;cursor:pointer}.lite-card[aria-expanded=true]{background:#23577e}.lite-detail{padding:16px;border:1px solid #597d9d;border-radius:12px;overflow-wrap:anywhere}.lite-detail[hidden]{display:none}.lite-detail li{margin:12px 0}.mpu-room-v3 button:focus-visible{outline:3px solid #8deaff;outline-offset:3px}';
  style.textContent += '.mpu-room-v3 .lite-grid{display:grid!important;grid-template-columns:repeat(auto-fit,minmax(min(100%,220px),1fr));gap:16px;width:100%;box-sizing:border-box}.mpu-room-v3 button.lite-card{min-height:100px;padding:20px;font-size:18px;color:#ffe4a6;background:#143658}.mpu-room-v3 .lite-items{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,135px),1fr));gap:12px}.mpu-room-v3 button.lite-tile{min-height:76px;width:100%;white-space:normal;text-align:center;background:#15324d;border:1px solid #b89a57;border-radius:10px;color:#ffe4a6;padding:12px;overflow-wrap:anywhere}.mpu-room-v3 button[aria-pressed=true]{background:#23577e}.lite-info{margin-top:20px;padding:16px;border-top:1px solid #597d9d}.lite-info[hidden]{display:none}';
  view.prepend(style);
  const banner=document.createElement('div');banner.style.cssText='height:clamp(100px,20vw,180px);border:1px solid #b89a57;border-radius:16px;margin:0 auto 24px;max-width:1000px;background:repeating-linear-gradient(120deg,transparent 0 38px,#80b9db18 39px 40px),linear-gradient(135deg,#204c70,#0b2038);display:grid;place-items:center;color:#f4d58d;font-size:clamp(20px,4vw,32px);letter-spacing:.12em';banner.textContent=room.title.toUpperCase();view.prepend(banner);
  panel.append(universeButton('Back to Portfolio Gallery', () => {
    history.pushState(null, '', location.pathname + location.search);
    showLobby().querySelector('[href="#' + room.id + '"]').focus();
  }));
  const groups = {
    experience: [['Explore by Industry',['Banking','Insurance','Healthcare','Medical Schools','Pharma','Manufacturing','Automotive','Semiconductor','Construction','Real Estate','Oil & Gas','Retail']],['Explore by Project Type',projectTypes]],
    lab: [['Solutions',labTopics],['Challenges & Hackathons',['Codegeist — In Progress']],['Games & Simulations',['Portfolio section — content to be added']]],
    content: [['Leadership & Strategy',[contentTopics[0]]],['Technology & Innovation',[contentTopics[1]]],['People Management',[contentTopics[2]]]],
    about: [['Professional Experience',['PMP','Project Management','Business Analysis']],['Core Competencies',['Project Governance','Stakeholder Management','Process Improvement','Risk Management','Change Management']],['Tools & Technology',['Microsoft Project','Smartsheet','Confluence','Asana','Miro','Microsoft Visio','Azure DevOps','SQL','Salesforce','GitHub','Figma','Claude','NotebookLM','Microsoft Copilot','Gemini','Perplexity','GitHub Pages','CapCut','Runway','ElevenLabs','HeyGen','Sora']]]
  };
  const grid=document.createElement('div'); grid.className='lite-grid';
  const detail=document.createElement('section'); detail.className='lite-detail'; detail.id='room-detail'; detail.hidden=true;
  for(const [title,items] of groups[room.id]||[]){
    const button=universeButton(title,()=>{
      const wasOpen=button.getAttribute('aria-expanded')==='true';
      grid.querySelectorAll('button').forEach(b=>b.setAttribute('aria-expanded','false'));
      detail.hidden=wasOpen;
      if(wasOpen)return;
      button.setAttribute('aria-expanded','true');
      const h=document.createElement('h2');h.textContent=title;
      const cards=document.createElement('div');cards.className='lite-items';
      const info=document.createElement('section');info.className='lite-info';info.hidden=true;
      for(const item of items){
        const tile=universeButton(item.split(' — ')[0],()=>{
          cards.querySelectorAll('button').forEach(b=>b.setAttribute('aria-pressed','false'));
          tile.setAttribute('aria-pressed','true');
          const heading=document.createElement('h3');heading.textContent=item.split(' — ')[0];
          const p=document.createElement('p');
          const industry=item==='Banking'?'Banking':item;
          const matches=room.id==='experience'&&title==='Explore by Industry'?projectTypes.filter(t=>(t.split(' — ')[1]||'').includes(industry)):[];
          p.textContent=matches.length?'Related project types':item.includes(' — ')?item.split(' — ').slice(1).join(' — '):'Detailed portfolio content is not yet published.';
          info.replaceChildren(heading,p);
          if(matches.length)info.append(universeList(matches.map(t=>t.split(' — ')[0])));
          info.hidden=false;
        });
        tile.className='lite-tile';tile.setAttribute('aria-pressed','false');cards.append(tile);
      }
      detail.replaceChildren(h,cards,info);
    });
    button.className='lite-card';button.setAttribute('aria-expanded','false');button.setAttribute('aria-controls','room-detail');grid.append(button);
  }
  view.append(grid,detail);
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
