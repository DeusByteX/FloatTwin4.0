import re
from pathlib import Path

html_path = Path("frontend/index.html")
content = html_path.read_text(encoding="utf-8")

# 1. Update Camera Presets bar in tab-3d-twin to include Drone Photo View and Environment Switcher
old_camera_bar = '''          <!-- Camera Buttons -->
          <div class="flex items-center gap-2 flex-wrap text-xs">
            <span class="text-slate-400 font-bold uppercase text-[10px]">Camera Presets:</span>
            <button onclick="setCameraView('orbit')" class="px-2.5 py-1 rounded-lg bg-slate-800 hover:bg-slate-700 text-slate-300 border border-slate-700 transition">Orbit Free</button>
            <button onclick="setCameraView('top')" class="px-2.5 py-1 rounded-lg bg-slate-800 hover:bg-slate-700 text-slate-300 border border-slate-700 transition">Top View</button>
            <button onclick="setCameraView('side')" class="px-2.5 py-1 rounded-lg bg-slate-800 hover:bg-slate-700 text-slate-300 border border-slate-700 transition">Side Waterline</button>
            <button onclick="setCameraView('platA')" class="px-2.5 py-1 rounded-lg bg-blue-900/60 hover:bg-blue-800 text-blue-300 border border-blue-700/50 transition">Platform A</button>
            <button onclick="setCameraView('platB')" class="px-2.5 py-1 rounded-lg bg-blue-900/60 hover:bg-blue-800 text-blue-300 border border-blue-700/50 transition">Platform B</button>
            <button onclick="setCameraView('platC')" class="px-2.5 py-1 rounded-lg bg-blue-900/60 hover:bg-blue-800 text-blue-300 border border-blue-700/50 transition">Platform C</button>
            <button onclick="setCameraView('platD')" class="px-2.5 py-1 rounded-lg bg-blue-900/60 hover:bg-blue-800 text-blue-300 border border-blue-700/50 transition">Platform D</button>
            <button onclick="setCameraView('inverter')" class="px-2.5 py-1 rounded-lg bg-purple-900/60 hover:bg-purple-800 text-purple-300 border border-purple-700/50 transition">Inverter</button>
          </div>'''

new_camera_bar = '''          <!-- Environment Mode & Photorealistic Camera Preset Bar -->
          <div class="flex items-center gap-2 flex-wrap text-xs">
            <!-- Environment Switcher -->
            <div class="flex items-center bg-slate-950 p-1 rounded-xl border border-slate-800 mr-2">
              <button id="btn-env-landscape" onclick="setEnvironmentMode('landscape')" class="px-3 py-1 rounded-lg font-bold text-xs bg-emerald-600 text-white shadow-md shadow-emerald-600/30 transition flex items-center gap-1.5">
                <span>🌾</span> Countryside Farm (Photo Match)
              </button>
              <button id="btn-env-reservoir" onclick="setEnvironmentMode('reservoir')" class="px-3 py-1 rounded-lg font-bold text-xs text-slate-400 hover:text-slate-200 transition flex items-center gap-1.5">
                <span>🌊</span> Floating Reservoir
              </button>
            </div>

            <span class="text-slate-400 font-bold uppercase text-[10px] ml-1">Camera:</span>
            <button onclick="setCameraView('drone_photo')" class="px-3 py-1 rounded-lg bg-cyan-600 hover:bg-cyan-500 text-white font-bold shadow-md shadow-cyan-600/30 transition flex items-center gap-1">
              <span>📸</span> Aerial Drone (Photo View)
            </button>
            <button onclick="setCameraView('row_walk')" class="px-2.5 py-1 rounded-lg bg-slate-800 hover:bg-slate-700 text-slate-300 border border-slate-700 transition flex items-center gap-1">
              <span>🚶</span> Row Walkthrough
            </button>
            <button onclick="setCameraView('satellite')" class="px-2.5 py-1 rounded-lg bg-slate-800 hover:bg-slate-700 text-slate-300 border border-slate-700 transition flex items-center gap-1">
              <span>🛰️</span> Satellite 90°
            </button>
            <button onclick="setCameraView('inverter')" class="px-2.5 py-1 rounded-lg bg-slate-800 hover:bg-slate-700 text-slate-300 border border-slate-700 transition flex items-center gap-1">
              <span>⚡</span> Inverter Cabin
            </button>
            <button onclick="setCameraView('orbit')" class="px-2.5 py-1 rounded-lg bg-slate-800 hover:bg-slate-700 text-slate-300 border border-slate-700 transition flex items-center gap-1">
              <span>🌐</span> Free Orbit
            </button>
          </div>'''

assert old_camera_bar in content, "Could not locate old camera bar in HTML"
content = content.replace(old_camera_bar, new_camera_bar, 1)

# 2. Add Photorealistic Farmland Texture Generator, Procedural Trees, Transformer Cabin, and Dual Environment Engine
landscape_code = """
    // =========================================================================
    // PHOTOREALISTIC UTILITY-SCALE AGRO-PV FARMLAND ENGINE (Matching Real Drone Aerial)
    // =========================================================================

    let currentEnvironmentMode = 'landscape'; // 'landscape' (Photo Mode) or 'reservoir'
    let landscapeGroupMini = null;
    let landscapeGroupFull = null;
    let reservoirGroupMini = null;
    let reservoirGroupFull = null;

    // Procedural Patchwork Farmland Texture (Lush green corn rows, golden sunflower fields, dirt roads)
    function createFarmlandCanvasTexture() {
      const canvas = document.createElement('canvas');
      canvas.width = 1024;
      canvas.height = 1024;
      const ctx = canvas.getContext('2d');

      // Base: Natural European Agricultural Loam Pasture
      ctx.fillStyle = '#345e22';
      ctx.fillRect(0, 0, 1024, 1024);

      // --- 1. Top-Left: Bright Emerald Corn / Crop Rows ---
      ctx.fillStyle = '#4c8a27';
      ctx.beginPath();
      ctx.moveTo(0, 0);
      ctx.lineTo(440, 0);
      ctx.lineTo(400, 360);
      ctx.lineTo(0, 310);
      ctx.closePath();
      ctx.fill();

      // Parallel crop tractor furrows
      ctx.strokeStyle = '#396d1b';
      ctx.lineWidth = 2.5;
      for (let x = 10; x < 420; x += 12) {
        ctx.beginPath();
        ctx.moveTo(x, 0);
        ctx.lineTo(x - 35, 330);
        ctx.stroke();
      }

      // --- 2. Top-Center & Top-Right: Sunlit Golden Sunflower / Canola Fields ---
      ctx.fillStyle = '#d9a71a';
      ctx.beginPath();
      ctx.moveTo(450, 0);
      ctx.lineTo(1024, 0);
      ctx.lineTo(1024, 280);
      ctx.lineTo(420, 240);
      ctx.closePath();
      ctx.fill();

      // Subtle texture stippling for flowers
      ctx.fillStyle = '#eab308';
      for (let i = 0; i < 400; i++) {
        const sx = 440 + Math.random() * 560;
        const sy = Math.random() * 260;
        ctx.fillRect(sx, sy, 3, 3);
      }

      // --- 3. Right: Harvested Wheat / Ploughed Loam Field ---
      ctx.fillStyle = '#785633';
      ctx.beginPath();
      ctx.moveTo(760, 290);
      ctx.lineTo(1024, 290);
      ctx.lineTo(1024, 750);
      ctx.lineTo(740, 720);
      ctx.closePath();
      ctx.fill();

      // Ploughed soil lines
      ctx.strokeStyle = '#5a3f23';
      ctx.lineWidth = 3;
      for (let y = 300; y < 740; y += 14) {
        ctx.beginPath();
        ctx.moveTo(750, y);
        ctx.lineTo(1024, y + 20);
        ctx.stroke();
      }

      // --- 4. Center-Left & Center-Right: Main Solar Array Pasture ---
      ctx.fillStyle = '#3c6c27';
      ctx.beginPath();
      ctx.moveTo(0, 320);
      ctx.lineTo(730, 250);
      ctx.lineTo(720, 1024);
      ctx.lineTo(0, 1024);
      ctx.closePath();
      ctx.fill();

      // Mowed grass rows beneath array
      ctx.strokeStyle = '#2d541c';
      ctx.lineWidth = 5;
      for (let x = 60; x < 720; x += 28) {
        ctx.beginPath();
        ctx.moveTo(x + 100, 320);
        ctx.lineTo(x, 1024);
        ctx.stroke();
      }

      // --- 5. Countryside Asphalt Highway & Farm Roads ---
      // Highway crossing diagonally across the fields
      ctx.strokeStyle = '#475569';
      ctx.lineWidth = 18;
      ctx.beginPath();
      ctx.moveTo(0, 160);
      ctx.lineTo(1024, 460);
      ctx.stroke();

      // White dashed center line
      ctx.strokeStyle = '#f8fafc';
      ctx.lineWidth = 2;
      ctx.setLineDash([8, 8]);
      ctx.beginPath();
      ctx.moveTo(0, 160);
      ctx.lineTo(1024, 460);
      ctx.stroke();
      ctx.setLineDash([]);

      // Sandy gravel access track running along solar farm perimeter
      ctx.strokeStyle = '#b0966a';
      ctx.lineWidth = 10;
      ctx.beginPath();
      ctx.moveTo(280, 250);
      ctx.lineTo(680, 370);
      ctx.lineTo(700, 920);
      ctx.lineTo(120, 950);
      ctx.stroke();

      const texture = new THREE.CanvasTexture(canvas);
      texture.wrapS = THREE.ClampToEdgeWrapping;
      texture.wrapT = THREE.ClampToEdgeWrapping;
      return texture;
    }

    // Procedural Realistic 3D Tree (Trunk + multi-sphere leafy canopy)
    function create3DTree(scale = 1.0, isCypress = false) {
      const tree = new THREE.Group();
      
      // Trunk
      const trunkMat = new THREE.MeshStandardMaterial({ color: 0x422a1d, roughness: 0.9 });
      const trunkGeo = new THREE.CylinderGeometry(0.25 * scale, 0.45 * scale, 4.0 * scale, 7);
      const trunk = new THREE.Mesh(trunkGeo, trunkMat);
      trunk.position.y = 2.0 * scale;
      trunk.castShadow = true;
      trunk.receiveShadow = true;
      tree.add(trunk);

      // Foliage
      const leafColors = [0x22541c, 0x2e6f24, 0x1d4717];
      if (isCypress) {
        const coneGeo = new THREE.ConeGeometry(1.4 * scale, 7.5 * scale, 7);
        const coneMat = new THREE.MeshStandardMaterial({ color: 0x183b14, roughness: 0.85, flatShading: true });
        const cone = new THREE.Mesh(coneGeo, coneMat);
        cone.position.y = 5.2 * scale;
        cone.castShadow = true;
        cone.receiveShadow = true;
        tree.add(cone);
      } else {
        for (let i = 0; i < 4; i++) {
          const foliageGeo = new THREE.DodecahedronGeometry((2.0 - i * 0.25) * scale, 1);
          const foliageMat = new THREE.MeshStandardMaterial({
            color: leafColors[i % leafColors.length],
            roughness: 0.88,
            flatShading: true
          });
          const foliage = new THREE.Mesh(foliageGeo, foliageMat);
          foliage.position.set(
            (Math.sin(i * 2.1) * 0.6) * scale,
            (4.0 + i * 1.3) * scale,
            (Math.cos(i * 2.1) * 0.6) * scale
          );
          foliage.castShadow = true;
          foliage.receiveShadow = true;
          tree.add(foliage);
        }
      }
      return tree;
    }

    // Utility Substation & Inverter Cabin (White building with terracotta roof matching photo)
    function createSubstationCabin() {
      const building = new THREE.Group();

      // Main concrete cabin
      const wallMat = new THREE.MeshStandardMaterial({ color: 0xf1f5f9, roughness: 0.7 });
      const wallGeo = new THREE.BoxGeometry(4.8, 3.2, 3.4);
      const walls = new THREE.Mesh(wallGeo, wallMat);
      walls.position.y = 1.6;
      walls.castShadow = true;
      walls.receiveShadow = true;
      building.add(walls);

      // Pitched terracotta roof
      const roofMat = new THREE.MeshStandardMaterial({ color: 0xa84a32, roughness: 0.65 });
      const roofGeo = new THREE.ConeGeometry(3.8, 1.4, 4);
      const roof = new THREE.Mesh(roofGeo, roofMat);
      roof.position.y = 3.9;
      roof.rotation.y = Math.PI / 4;
      roof.castShadow = true;
      building.add(roof);

      // Inverter cooling louvers & doors
      const ventMat = new THREE.MeshStandardMaterial({ color: 0x1e293b, metalness: 0.8, roughness: 0.2 });
      const vent = new THREE.Mesh(new THREE.PlaneGeometry(1.8, 1.2), ventMat);
      vent.position.set(0, 1.6, 1.71);
      building.add(vent);

      // Concrete equipment base pad
      const padMat = new THREE.MeshStandardMaterial({ color: 0x94a3b8, roughness: 0.9 });
      const pad = new THREE.Mesh(new THREE.BoxGeometry(6.0, 0.3, 4.6), padMat);
      pad.position.y = 0.15;
      pad.receiveShadow = true;
      building.add(pad);

      return building;
    }

    // Build Complete Photorealistic Agro-PV Solar Farm (22 parallel angled rows matching the photo)
    function buildPhotorealisticLandscapeFarm(scene, isFull = false) {
      const root = new THREE.Group();
      root.name = 'LandscapeSolarFarmRoot';

      // 1. Vast Rolling Agricultural Farmland Terrain (380m x 380m)
      const terrainTexture = createFarmlandCanvasTexture();
      const terrainGeo = new THREE.PlaneGeometry(360, 360, 48, 48);
      const terrainMat = new THREE.MeshStandardMaterial({
        map: terrainTexture,
        roughness: 0.9,
        metalness: 0.05
      });
      const terrain = new THREE.Mesh(terrainGeo, terrainMat);
      terrain.rotation.x = -Math.PI / 2;
      terrain.position.set(0, 0, 0);
      terrain.receiveShadow = true;
      root.add(terrain);

      // Materials for Solar Tables and Steel Ground Racks
      const panelTexture = createSolarPanelTexture();
      const panelMat = new THREE.MeshStandardMaterial({
        map: panelTexture,
        metalness: 0.6,
        roughness: 0.22
      });
      const steelMat = new THREE.MeshStandardMaterial({
        color: 0x94a3b8,
        metalness: 0.85,
        roughness: 0.3
      });

      // 2. Photorealistic Racking & PV Tables: 22 Angled Parallel Rows
      // Matching the exact trapezoid configuration from the user's photo
      const totalRows = 22;
      const rowSpacing = 5.2; // 5.2m row pitch to prevent inter-row shading
      const panelWidth = 2.4;
      const panelLength = 1.4;
      const tiltRad = 0.42; // ~24 degree optimal tilt

      let panelGlobalIndex = 0;

      for (let r = 0; r < totalRows; r++) {
        // Calculate row start and length matching the real farm's angled perimeter
        const zPos = -55 + r * rowSpacing;
        
        let rowModulesCount = 38;
        let xStart = -48;
        
        // Left wedge lead-in (Rows 0 to 6 taper outward just like in the photo)
        if (r < 7) {
          rowModulesCount = 14 + r * 4;
          xStart = -48 + (7 - r) * 3.8;
        } else if (r > 16) {
          // Right taper along the road boundary
          rowModulesCount = 38 - (r - 16) * 3;
        }

        const rowGroup = new THREE.Group();
        rowGroup.position.set(0, 0, zPos);

        // Ground-mounting vertical galvanized steel legs & diagonal purlins
        const legGeo = new THREE.CylinderGeometry(0.06, 0.06, 1.4, 6);
        const purlinGeo = new THREE.CylinderGeometry(0.04, 0.04, 1.6, 6);

        for (let col = 0; col < rowModulesCount; col += 4) {
          const lx = xStart + col * 2.45;
          
          // Front leg (shorter)
          const frontLeg = new THREE.Mesh(legGeo, steelMat);
          frontLeg.position.set(lx, 0.7, 0.4);
          frontLeg.castShadow = true;
          rowGroup.add(frontLeg);

          // Rear leg (taller for tilt)
          const rearLeg = new THREE.Mesh(new THREE.CylinderGeometry(0.06, 0.06, 1.9, 6), steelMat);
          rearLeg.position.set(lx, 0.95, -0.4);
          rearLeg.castShadow = true;
          rowGroup.add(rearLeg);

          // Diagonal brace
          const brace = new THREE.Mesh(purlinGeo, steelMat);
          brace.position.set(lx, 0.85, 0);
          brace.rotation.x = tiltRad;
          brace.castShadow = true;
          rowGroup.add(brace);
        }

        // Horizontal longitudinal torque tube running the full row length
        const rowWidth = rowModulesCount * 2.45;
        const tubeGeo = new THREE.CylinderGeometry(0.05, 0.05, rowWidth, 6);
        const tube = new THREE.Mesh(tubeGeo, steelMat);
        tube.rotation.z = Math.PI / 2;
        tube.position.set(xStart + rowWidth / 2, 1.1, 0);
        tube.castShadow = true;
        rowGroup.add(tube);

        // Individual PV Modules across the row
        for (let m = 0; m < rowModulesCount; m++) {
          const px = xStart + m * 2.45;
          const panelGeo = new THREE.BoxGeometry(panelWidth, 0.06, panelLength);
          const pMat = panelMat.clone();
          const pMesh = new THREE.Mesh(panelGeo, pMat);

          pMesh.rotation.x = tiltRad;
          pMesh.position.set(px, 1.15, 0);
          pMesh.castShadow = true;
          pMesh.receiveShadow = false;

          const pId = `PANEL_${String((panelGlobalIndex % 200) + 1).padStart(3, '0')}`;
          pMesh.userData = {
            assetId: pId,
            index: panelGlobalIndex % 200,
            row: r + 1,
            col: m + 1,
            type: 'PANEL',
            status: 'NORMAL'
          };

          rowGroup.add(pMesh);

          // Register in telemetry tracking array if within the 200 physical modules
          if (panelGlobalIndex < 200) {
            panelMeshes.push({ id: pId, mesh: pMesh, platform: `ROW_${r + 1}`, index: panelGlobalIndex });
          }
          panelGlobalIndex++;
        }

        root.add(rowGroup);
      }

      // 3. Central Inverter & Electrical Substation Shelter (Seen in photo next to the row edge)
      const cabin = createSubstationCabin();
      cabin.position.set(-28, 0, -2);
      cabin.userData = { assetId: 'INV_001', type: 'INVERTER' };
      root.add(cabin);

      // 4. Procedural Countryside Trees & Agricultural Hedgerows (Matching photo)
      // Trees lining the highway and perimeter
      const treePositions = [
        // Roadside trees along top highway
        [-70, 0, -65], [-50, 0, -58], [-30, 0, -52], [-10, 0, -45], [10, 0, -38], [30, 0, -32], [50, 0, -26], [70, 0, -20],
        // Trees clustering around distant farmstead (top-center)
        [-15, 0, -85], [-8, 0, -92], [2, 0, -88], [12, 0, -95], [20, 0, -84],
        // Tall cypress trees bordering sunflower field
        [65, 0, -75], [78, 0, -80], [90, 0, -76], [105, 0, -82],
        // Western perimeter tree line
        [-85, 0, -10], [-88, 0, 15], [-90, 0, 40], [-86, 0, 65], [-82, 0, 90]
      ];

      treePositions.forEach(([tx, ty, tz], idx) => {
        const isCypress = idx >= 13 && idx <= 16;
        const scale = 0.85 + (idx % 4) * 0.25;
        const tree = create3DTree(scale, isCypress);
        tree.position.set(tx, ty, tz);
        root.add(tree);
      });

      // 5. Traditional French Farmstead Barns in Distant Background
      const barnMat = new THREE.MeshStandardMaterial({ color: 0xe2e8f0, roughness: 0.8 });
      const barnRoofMat = new THREE.MeshStandardMaterial({ color: 0x991b1b, roughness: 0.6 });

      const barn1 = new THREE.Mesh(new THREE.BoxGeometry(10, 5, 8), barnMat);
      barn1.position.set(5, 2.5, -92);
      barn1.castShadow = true;
      const roof1 = new THREE.Mesh(new THREE.ConeGeometry(7.5, 2.8, 4), barnRoofMat);
      roof1.position.set(5, 6.4, -92);
      roof1.rotation.y = Math.PI / 4;
      root.add(barn1);
      root.add(roof1);

      return root;
    }

    // Switch between Countryside Farmland (Photo Mode) and Floating Reservoir
    function setEnvironmentMode(mode) {
      currentEnvironmentMode = mode;
      
      const btnLand = document.getElementById('btn-env-landscape');
      const btnRes = document.getElementById('btn-env-reservoir');

      if (mode === 'landscape') {
        if (btnLand) btnLand.className = 'px-3 py-1 rounded-lg font-bold text-xs bg-emerald-600 text-white shadow-md shadow-emerald-600/30 transition flex items-center gap-1.5';
        if (btnRes) btnRes.className = 'px-3 py-1 rounded-lg font-bold text-xs text-slate-400 hover:text-slate-200 transition flex items-center gap-1.5';
        
        if (landscapeGroupFull) landscapeGroupFull.visible = true;
        if (landscapeGroupMini) landscapeGroupMini.visible = true;
        if (reservoirGroupFull) reservoirGroupFull.visible = false;
        if (reservoirGroupMini) reservoirGroupMini.visible = false;
      } else {
        if (btnLand) btnLand.className = 'px-3 py-1 rounded-lg font-bold text-xs text-slate-400 hover:text-slate-200 transition flex items-center gap-1.5';
        if (btnRes) btnRes.className = 'px-3 py-1 rounded-lg font-bold text-xs bg-cyan-600 text-white shadow-md shadow-cyan-600/30 transition flex items-center gap-1.5';
        
        if (landscapeGroupFull) landscapeGroupFull.visible = false;
        if (landscapeGroupMini) landscapeGroupMini.visible = false;
        if (reservoirGroupFull) reservoirGroupFull.visible = true;
        if (reservoirGroupMini) reservoirGroupMini.visible = true;
      }
    }
"""

# Insert the landscape code before buildSolarFarm3D
content = content.replace("    // --- Build Realistic Floating Solar Farm & Environment ---", landscape_code + "\n    // --- Build Realistic Floating Solar Farm & Environment ---")

# 3. Update buildSolarFarm3D to wrap reservoir meshes in a group
old_build_top = """    function buildSolarFarm3D(scene, isFull = false) {
      // 1. Natural Reservoir Water (Large plane with specular reflection)"""

new_build_top = """    function buildSolarFarm3D(scene, isFull = false) {
      // 0. Build the Photorealistic Landscape Farmland Farm (Matching the photo!)
      const landFarm = buildPhotorealisticLandscapeFarm(scene, isFull);
      if (isFull) landscapeGroupFull = landFarm; else landscapeGroupMini = landFarm;
      scene.add(landFarm);

      // Group containing original floating reservoir meshes
      const resGroup = new THREE.Group();
      resGroup.name = 'ReservoirSolarFarmGroup';
      resGroup.visible = false; // Landscape mode active by default
      if (isFull) reservoirGroupFull = resGroup; else reservoirGroupMini = resGroup;
      scene.add(resGroup);

      // 1. Natural Reservoir Water (Large plane with specular reflection)"""

assert old_build_top in content, "Could not find old buildSolarFarm3D header"
content = content.replace(old_build_top, new_build_top, 1)

# Make reservoir elements add to resGroup instead of scene
content = content.replace("scene.add(water);", "resGroup.add(water);")
content = content.replace("scene.add(terrainGroup);", "resGroup.add(terrainGroup);")

# 4. Enable PCF Soft Shadows and ACES Filmic Tone Mapping in init3D
old_mini_renderer = """        miniRenderer = new THREE.WebGLRenderer({ antialias: true, powerPreference: 'high-performance' });
        miniRenderer.setSize(miniContainer.clientWidth, miniContainer.clientHeight);
        miniRenderer.setPixelRatio(window.devicePixelRatio);"""

new_mini_renderer = """        miniRenderer = new THREE.WebGLRenderer({ antialias: true, powerPreference: 'high-performance' });
        miniRenderer.setSize(miniContainer.clientWidth, miniContainer.clientHeight);
        miniRenderer.setPixelRatio(window.devicePixelRatio);
        miniRenderer.shadowMap.enabled = true;
        miniRenderer.shadowMap.type = THREE.PCFSoftShadowMap;
        miniRenderer.toneMapping = THREE.ACESFilmicToneMapping;
        miniRenderer.toneMappingExposure = 1.15;"""

content = content.replace(old_mini_renderer, new_mini_renderer)

old_full_renderer = """        fullRenderer = new THREE.WebGLRenderer({ antialias: true, powerPreference: 'high-performance' });
        fullRenderer.setSize(fullContainer.clientWidth, fullContainer.clientHeight);
        fullRenderer.setPixelRatio(window.devicePixelRatio);"""

new_full_renderer = """        fullRenderer = new THREE.WebGLRenderer({ antialias: true, powerPreference: 'high-performance' });
        fullRenderer.setSize(fullContainer.clientWidth, fullContainer.clientHeight);
        fullRenderer.setPixelRatio(window.devicePixelRatio);
        fullRenderer.shadowMap.enabled = true;
        fullRenderer.shadowMap.type = THREE.PCFSoftShadowMap;
        fullRenderer.toneMapping = THREE.ACESFilmicToneMapping;
        fullRenderer.toneMappingExposure = 1.18;"""

content = content.replace(old_full_renderer, new_full_renderer)

# Configure fullDirLight shadow parameters
old_full_light = """        fullDirLight = new THREE.DirectionalLight(0xffedd5, 1.3);
        fullDirLight.position.set(60, 80, 40);
        fullScene.add(fullDirLight);"""

new_full_light = """        fullDirLight = new THREE.DirectionalLight(0xffedd5, 1.4);
        fullDirLight.position.set(60, 85, 45);
        fullDirLight.castShadow = true;
        fullDirLight.shadow.mapSize.width = 2048;
        fullDirLight.shadow.mapSize.height = 2048;
        fullDirLight.shadow.camera.near = 1.0;
        fullDirLight.shadow.camera.far = 400;
        fullDirLight.shadow.camera.left = -140;
        fullDirLight.shadow.camera.right = 140;
        fullDirLight.shadow.camera.top = 140;
        fullDirLight.shadow.camera.bottom = -140;
        fullDirLight.shadow.bias = -0.0003;
        fullScene.add(fullDirLight);"""

content = content.replace(old_full_light, new_full_light)

# 5. Add exact Camera Presets including Aerial Drone Photo View
old_camera_views = """      if (preset === 'orbit' || preset === 'reset') {
        fullCamera.position.set(0, 45, 70);
        fullControls.target.set(0, 0, 0);
      } else if (preset === 'top') {
        fullCamera.position.set(0, 85, 0.01);
        fullControls.target.set(0, 0, 0);
      } else if (preset === 'side') {
        fullCamera.position.set(0, 3, 65);
        fullControls.target.set(0, 0, 0);"""

new_camera_views = """      if (preset === 'drone_photo') {
        // Exact Aerial Drone Bird's-Eye Perspective matching the user's uploaded photo!
        fullCamera.position.set(-68, 62, 74);
        fullControls.target.set(12, 0, -10);
      } else if (preset === 'row_walk') {
        // Eye-level walkthrough looking down the row aisle
        fullCamera.position.set(8, 1.8, 22);
        fullControls.target.set(8, 1.8, -35);
      } else if (preset === 'satellite' || preset === 'top') {
        // 90-degree plan orthomosaic
        fullCamera.position.set(0, 150, 0.01);
        fullControls.target.set(0, 0, 0);
      } else if (preset === 'orbit' || preset === 'reset') {
        fullCamera.position.set(-45, 48, 60);
        fullControls.target.set(0, 0, 0);
      } else if (preset === 'side') {
        fullCamera.position.set(0, 3, 65);
        fullControls.target.set(0, 0, 0);"""

assert old_camera_views in content, "Could not find old camera views"
content = content.replace(old_camera_views, new_camera_views, 1)

html_path.write_text(content, encoding="utf-8")
print("Successfully upgraded 3D engine to photorealistic Agro-PV landscape farm matching user image!")
