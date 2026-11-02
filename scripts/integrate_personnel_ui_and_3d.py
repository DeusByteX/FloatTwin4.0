import re
from pathlib import Path

html_path = Path("frontend/index.html")
content = html_path.read_text(encoding="utf-8")

# 1. Add navbar button for Crew tab
old_nav_button = '''    <button onclick="switchTab('reports')" id="tab-btn-reports" class="tab-btn px-3 py-1.5 rounded-lg text-slate-400 hover:text-slate-200 hover:bg-slate-800 transition flex items-center gap-1.5">
      <span>📄</span> Executive Reports
    </button>'''

new_nav_button = '''    <button onclick="switchTab('crew')" id="tab-btn-crew" class="tab-btn px-3 py-1.5 rounded-lg text-slate-400 hover:text-slate-200 hover:bg-slate-800 transition flex items-center gap-1.5">
      <span class="flex items-center gap-1.5">👷 Operations Crew <span class="px-1.5 py-0.2 rounded-full bg-emerald-500/20 text-emerald-300 text-[10px] font-bold">5</span></span>
    </button>
    <button onclick="switchTab('reports')" id="tab-btn-reports" class="tab-btn px-3 py-1.5 rounded-lg text-slate-400 hover:text-slate-200 hover:bg-slate-800 transition flex items-center gap-1.5">
      <span>📄</span> Executive Reports
    </button>'''

assert old_nav_button in content, "Could not find reports button in nav"
content = content.replace(old_nav_button, new_nav_button, 1)

# 2. Add 3D Worker Model & Quadcopter Generator code in JS
worker_3d_code = '''
    // =========================================================================
    // 3D AUTONOMOUS OPERATIONS CREW & FLEET MODELS (5 Field Specialists)
    // =========================================================================
    let workerMeshes = [];
    let inspectionDroneMesh = null;

    function create3DWorkerFigure(config) {
      const worker = new THREE.Group();
      worker.name = `Worker_${config.id}`;

      // Boots
      const bootMat = new THREE.MeshStandardMaterial({ color: 0x1f2421, roughness: 0.8 });
      const bootGeo = new THREE.BoxGeometry(0.24, 0.22, 0.42);
      const leftBoot = new THREE.Mesh(bootGeo, bootMat);
      leftBoot.position.set(-0.16, 0.11, 0.05);
      leftBoot.castShadow = true;
      const rightBoot = leftBoot.clone();
      rightBoot.position.x = 0.16;
      worker.add(leftBoot);
      worker.add(rightBoot);

      // Navy Work Pants / Legs
      const pantsMat = new THREE.MeshStandardMaterial({ color: 0x1e293b, roughness: 0.9 });
      const legGeo = new THREE.CylinderGeometry(0.11, 0.11, 0.82, 8);
      const leftLeg = new THREE.Mesh(legGeo, pantsMat);
      leftLeg.position.set(-0.16, 0.62, 0);
      leftLeg.castShadow = true;
      const rightLeg = leftLeg.clone();
      rightLeg.position.x = 0.16;
      worker.add(leftLeg);
      worker.add(rightLeg);

      // Torso with High-Vis Safety Vest
      const torsoMat = new THREE.MeshStandardMaterial({
        color: config.vestColor || 0xf97316, // Fluorescent orange or high-vis neon yellow
        roughness: 0.65
      });
      const torsoGeo = new THREE.BoxGeometry(0.52, 0.72, 0.32);
      const torso = new THREE.Mesh(torsoGeo, torsoMat);
      torso.position.y = 1.38;
      torso.castShadow = true;
      torso.receiveShadow = true;
      worker.add(torso);

      // Silver Retroreflective Safety Stripes on Vest
      const stripeMat = new THREE.MeshStandardMaterial({ color: 0xe2e8f0, roughness: 0.3, metalness: 0.4 });
      const stripe = new THREE.Mesh(new THREE.BoxGeometry(0.54, 0.08, 0.34), stripeMat);
      stripe.position.y = 1.38;
      worker.add(stripe);

      // Head & Neck
      const skinMat = new THREE.MeshStandardMaterial({ color: 0xd4a373, roughness: 0.7 });
      const headGeo = new THREE.SphereGeometry(0.18, 12, 12);
      const head = new THREE.Mesh(headGeo, skinMat);
      head.position.y = 1.92;
      head.castShadow = true;
      worker.add(head);

      // Safety Hardhat
      const hatMat = new THREE.MeshStandardMaterial({ color: config.hatColor || 0xfacc15, roughness: 0.5 });
      const hatGeo = new THREE.SphereGeometry(0.22, 12, 8, 0, Math.PI * 2, 0, Math.PI / 2);
      const hat = new THREE.Mesh(hatGeo, hatMat);
      hat.position.y = 1.96;
      hat.castShadow = true;
      const brim = new THREE.Mesh(new THREE.CylinderGeometry(0.27, 0.27, 0.04, 12), hatMat);
      brim.position.y = 1.94;
      worker.add(hat);
      worker.add(brim);

      // Specialized Equipment Tool in Hand
      if (config.tool === 'tablet') {
        // SCADA Rugged Tablet
        const tabletMat = new THREE.MeshStandardMaterial({ color: 0x0f172a, roughness: 0.3 });
        const screenMat = new THREE.MeshBasicMaterial({ color: 0x38bdf8 });
        const tabBox = new THREE.Mesh(new THREE.BoxGeometry(0.35, 0.24, 0.04), tabletMat);
        const screen = new THREE.Mesh(new THREE.PlaneGeometry(0.31, 0.20), screenMat);
        tabBox.position.set(0.22, 1.35, 0.28);
        tabBox.rotation.x = -Math.PI / 4;
        screen.position.set(0.22, 1.35, 0.31);
        screen.rotation.x = -Math.PI / 4;
        worker.add(tabBox);
        worker.add(screen);
      } else if (config.tool === 'multimeter') {
        // IV-Tester Multimeter & Test Probes
        const meterMat = new THREE.MeshStandardMaterial({ color: 0xeab308, roughness: 0.4 });
        const meter = new THREE.Mesh(new THREE.BoxGeometry(0.16, 0.26, 0.08), meterMat);
        meter.position.set(0.24, 1.25, 0.24);
        worker.add(meter);
      } else if (config.tool === 'wash_rig') {
        // High-Pressure Deionized Spray Wand
        const wandMat = new THREE.MeshStandardMaterial({ color: 0x64748b, metalness: 0.8 });
        const wand = new THREE.Mesh(new THREE.CylinderGeometry(0.02, 0.02, 1.4), wandMat);
        wand.position.set(0.25, 1.2, 0.2);
        wand.rotation.z = Math.PI / 6;
        worker.add(wand);
      } else if (config.tool === 'drone_gcs') {
        // Drone Ground Control Station Remote
        const gcsMat = new THREE.MeshStandardMaterial({ color: 0x1e293b, roughness: 0.3 });
        const gcs = new THREE.Mesh(new THREE.BoxGeometry(0.28, 0.18, 0.06), gcsMat);
        gcs.position.set(0.0, 1.30, 0.26);
        gcs.rotation.x = -Math.PI / 5;
        worker.add(gcs);
      }

      // Metadata for raycasting and inspection clicks
      worker.userData = {
        workerId: config.id,
        name: config.name,
        role: config.role,
        station: config.station,
        type: 'PERSONNEL'
      };

      // Set recursive userData for all children meshes
      worker.traverse((child) => {
        if (child.isMesh) {
          child.userData = worker.userData;
        }
      });

      return worker;
    }

    // High-Resolution 3D Thermal Inspection Quadcopter Drone
    function create3DInspectionDrone() {
      const drone = new THREE.Group();
      drone.name = 'ThermalInspectionDrone';

      // Carbon Fiber Drone Body
      const bodyMat = new THREE.MeshStandardMaterial({ color: 0x0f172a, roughness: 0.3, metalness: 0.7 });
      const body = new THREE.Mesh(new THREE.BoxGeometry(1.2, 0.22, 1.2), bodyMat);
      body.castShadow = true;
      drone.add(body);

      // 4 Carbon Arms with Brushless Motors
      const armMat = new THREE.MeshStandardMaterial({ color: 0x334155, metalness: 0.8 });
      const propMat = new THREE.MeshStandardMaterial({ color: 0xe2e8f0, transparent: true, opacity: 0.65 });
      const rotorPositions = [[0.8, 0.8], [-0.8, 0.8], [0.8, -0.8], [-0.8, -0.8]];
      
      drone.rotors = [];
      rotorPositions.forEach(([rx, rz]) => {
        const arm = new THREE.Mesh(new THREE.CylinderGeometry(0.04, 0.04, 1.1), armMat);
        arm.position.set(rx * 0.5, 0, rz * 0.5);
        arm.rotation.z = Math.PI / 2;
        arm.rotation.y = Math.atan2(rz, rx);
        drone.add(arm);

        const motor = new THREE.Mesh(new THREE.CylinderGeometry(0.1, 0.1, 0.18), armMat);
        motor.position.set(rx, 0.08, rz);
        drone.add(motor);

        // Spinning Propeller Disc
        const prop = new THREE.Mesh(new THREE.CylinderGeometry(0.48, 0.48, 0.015, 16), propMat);
        prop.position.set(rx, 0.18, rz);
        drone.add(prop);
        drone.rotors.push(prop);
      });

      // Radiometric Thermal Gimbal Camera (Glowing cyan lens)
      const camMat = new THREE.MeshStandardMaterial({ color: 0x1e293b, metalness: 0.9 });
      const lensMat = new THREE.MeshBasicMaterial({ color: 0x06b6d4 });
      const gimbal = new THREE.Mesh(new THREE.SphereGeometry(0.18, 12, 12), camMat);
      const lens = new THREE.Mesh(new THREE.CylinderGeometry(0.08, 0.08, 0.06), lensMat);
      lens.rotation.x = Math.PI / 2;
      lens.position.z = 0.14;
      gimbal.position.y = -0.16;
      gimbal.add(lens);
      drone.add(gimbal);

      // Navigation Strobe Lights
      const strobeGeo = new THREE.SphereGeometry(0.06, 8, 8);
      const redStrobe = new THREE.Mesh(strobeGeo, new THREE.MeshBasicMaterial({ color: 0xef4444 }));
      redStrobe.position.set(-0.8, -0.05, 0.8);
      const greenStrobe = new THREE.Mesh(strobeGeo, new THREE.MeshBasicMaterial({ color: 0x22c55e }));
      greenStrobe.position.set(0.8, -0.05, 0.8);
      drone.add(redStrobe);
      drone.add(greenStrobe);

      drone.userData = {
        workerId: 'DRONE_005',
        name: 'Aisha Al-Mansoor (Autonomous Flight Drone)',
        role: 'Thermal IR Drone Surveyor',
        type: 'PERSONNEL'
      };
      drone.traverse(c => { if (c.isMesh) c.userData = drone.userData; });

      return drone;
    }
'''

# Insert worker 3D code before buildPhotorealisticLandscapeFarm
content = content.replace("    // Build Complete Photorealistic Agro-PV Solar Farm", worker_3d_code + "\n    // Build Complete Photorealistic Agro-PV Solar Farm")

# 3. Add spawning of the 5 workers inside buildPhotorealisticLandscapeFarm
crew_spawn_code = '''
      // 6. Spawn the 5 Autonomous Plant Operations & Maintenance Personnel
      const crewConfigs = [
        {
          id: 'OP_001',
          name: 'Rajesh Sharma',
          role: 'Senior SCADA & Plant Control Engineer',
          station: 'Central Inverter Substation',
          vestColor: 0x2563eb, // High-vis blue vest
          hatColor: 0xffffff,  // White engineer hardhat
          tool: 'tablet',
          pos: [-24.5, 0, -1.8],
          rotY: Math.PI / 2
        },
        {
          id: 'TECH_002',
          name: 'Elena Rostova',
          role: 'Field Diagnostics & String Technician',
          station: 'Row 8 Array Tables',
          vestColor: 0x16a34a, // Green safety vest
          hatColor: 0xfacc15,  // Yellow technician hardhat
          tool: 'multimeter',
          pos: [-8.0, 0, -16.0],
          rotY: 0.3
        },
        {
          id: 'ENV_003',
          name: 'Mateo Gomez',
          role: 'Environmental & Array Cleaning Specialist',
          station: 'Gravel Service Track & Wash Rig',
          vestColor: 0x0284c7, // Cyan/sky safety vest
          hatColor: 0xffffff,
          tool: 'wash_rig',
          pos: [-34.0, 0, 18.0],
          rotY: -0.6
        },
        {
          id: 'ELEC_004',
          name: 'Viktor Becker',
          role: 'High-Voltage Substation & Electrical Specialist',
          station: '33 kV Step-Up Transformer',
          vestColor: 0xea580c, // High-vis orange vest
          hatColor: 0xfacc15,
          tool: 'toolbox',
          pos: [-30.5, 0, -7.5],
          rotY: Math.PI
        },
        {
          id: 'DRONE_005',
          name: 'Aisha Al-Mansoor',
          role: 'Autonomous IR Drone Fleet Surveyor',
          station: 'Western Perimeter Drone Helipad',
          vestColor: 0x9333ea, // Purple tech vest
          hatColor: 0xffffff,
          tool: 'drone_gcs',
          pos: [-50.0, 0, 4.0],
          rotY: 0.8
        }
      ];

      crewConfigs.forEach(cfg => {
        const workerMesh = create3DWorkerFigure(cfg);
        workerMesh.position.set(cfg.pos[0], cfg.pos[1], cfg.pos[2]);
        workerMesh.rotation.y = cfg.rotY;
        root.add(workerMesh);
        if (isFull) workerMeshes.push(workerMesh);
      });

      // Spawn the Autonomous Thermal Drone hovering above Row 6
      const drone = create3DInspectionDrone();
      drone.position.set(-15, 12.5, -20);
      root.add(drone);
      if (isFull) inspectionDroneMesh = drone;
'''

old_return_root = "      return root;\n    }"
assert old_return_root in content, "Could not find return root in buildPhotorealisticLandscapeFarm"
content = content.replace(old_return_root, crew_spawn_code + "\n      return root;\n    }", 1)

# 4. Animate the drone rotors and hover in animate3D
old_animate_anemometer = "      // 2. Weather Mast 3-Cup Anemometer Rotation"
drone_animate_code = """      // Rotate inspection drone propellers and subtle hovering bobbing
      if (inspectionDroneMesh) {
        if (inspectionDroneMesh.rotors) {
          inspectionDroneMesh.rotors.forEach(r => { r.rotation.y += 0.85; });
        }
        inspectionDroneMesh.position.y = 12.5 + Math.sin(elapsed * 2.2) * 0.35;
        inspectionDroneMesh.position.x = -15 + Math.sin(elapsed * 0.4) * 8.0;
        inspectionDroneMesh.rotation.y = Math.sin(elapsed * 0.4) * 0.2;
      }

      // 2. Weather Mast 3-Cup Anemometer Rotation"""

content = content.replace(old_animate_anemometer, drone_animate_code, 1)

# 5. Add Personnel Tab HTML content
crew_tab_html = '''
    <!-- ===================================================================== -->
    <!-- Operations Crew & Plant Management Tab (5 Specialists) -->
    <!-- ===================================================================== -->
    <div id="tab-crew" class="tab-content hidden space-y-5">
      <!-- Crew Header Summary -->
      <div class="bg-gradient-to-r from-slate-900 via-indigo-950/40 to-slate-900 border border-slate-800 rounded-2xl p-6 shadow-2xl">
        <div class="flex flex-wrap items-center justify-between gap-4">
          <div>
            <div class="flex items-center gap-2.5">
              <span class="text-xl">👷</span>
              <h2 class="text-lg font-bold text-white">Autonomous Solar Plant Operations & Maintenance Team</h2>
              <span class="text-xs px-2.5 py-0.5 rounded-full bg-emerald-500/20 text-emerald-300 border border-emerald-500/30 font-bold">5 SPECIALISTS ON-DUTY</span>
            </div>
            <p class="text-xs text-slate-400 mt-1">Autonomous field engineers executing real cyber-physical plant management, diagnostics, and dispatch in the digital twin.</p>
          </div>

          <div class="flex items-center gap-3">
            <div class="bg-slate-800/80 border border-slate-700/60 px-3.5 py-2 rounded-xl text-xs">
              <span class="text-slate-400 block text-[10px] uppercase font-bold">Crew Readiness</span>
              <span class="font-extrabold text-emerald-400 font-mono text-sm">100.0% READY</span>
            </div>
            <div class="bg-slate-800/80 border border-slate-700/60 px-3.5 py-2 rounded-xl text-xs">
              <span class="text-slate-400 block text-[10px] uppercase font-bold">Safety Compliance</span>
              <span class="font-extrabold text-cyan-400 font-mono text-sm">ZERO INCIDENTS</span>
            </div>
          </div>
        </div>
      </div>

      <!-- 5 Crew Member Cards Grid -->
      <div class="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4" id="crew-cards-container">
        <!-- Dynamically rendered via JS -->
      </div>

      <!-- Live Work Orders & Maintenance Audit Trail -->
      <div class="bg-slate-900 border border-slate-800 rounded-2xl p-5 shadow-2xl space-y-4">
        <div class="flex items-center justify-between border-b border-slate-800 pb-3">
          <div class="flex items-center gap-2">
            <span class="text-base">📋</span>
            <h3 class="font-bold text-white text-sm">Field Work Orders & Maintenance History</h3>
          </div>
          <span class="text-[11px] text-slate-400" id="crew-work-orders-count">Loading active orders...</span>
        </div>

        <div class="overflow-x-auto">
          <table class="w-full text-left text-xs">
            <thead>
              <tr class="border-b border-slate-800 text-slate-400 font-mono text-[11px]">
                <th class="py-2.5 px-3">Order ID</th>
                <th class="py-2.5 px-3">Assigned Specialist</th>
                <th class="py-2.5 px-3">Maintenance Task</th>
                <th class="py-2.5 px-3">Target Asset</th>
                <th class="py-2.5 px-3">Priority</th>
                <th class="py-2.5 px-3">Status / Progress</th>
              </tr>
            </thead>
            <tbody id="crew-work-orders-table-body" class="divide-y divide-slate-800/60 text-slate-200">
              <tr><td colspan="6" class="text-center py-6 text-slate-500">Connecting to personnel engine...</td></tr>
            </tbody>
          </table>
        </div>
      </div>
    </div>
'''

# Insert crew tab HTML right before tab-reports
content = content.replace('    <!-- ===================================================================== -->\n    <!-- Executive Reports Tab -->', crew_tab_html + '\n    <!-- ===================================================================== -->\n    <!-- Executive Reports Tab -->')

# 6. Add JavaScript functions for polling crew data, manual dispatch, and dossier modal
crew_js_code = '''
    // =========================================================================
    // FIELD PERSONNEL & CREW OPERATIONS LOGIC
    // =========================================================================
    let crewData = [];

    async function pollCrewData() {
      try {
        const res = await fetch('/api/personnel/crew');
        if (!res.ok) return;
        const data = await res.json();
        crewData = data.workers || [];

        renderCrewCards(crewData);
        renderWorkOrders(data.active_orders || [], data.recent_completed_orders || []);
      } catch (err) {
        console.debug('Crew data poll:', err);
      }
    }

    function renderCrewCards(workers) {
      const container = document.getElementById('crew-cards-container');
      if (!container) return;

      const actionsMap = {
        'OP_001': { label: 'Audit Inverter Substation', action: 'inverter_audit', btnColor: 'bg-blue-600 hover:bg-blue-500' },
        'TECH_002': { label: 'Test & Replace Defective Modules', action: 'module_inspection', btnColor: 'bg-emerald-600 hover:bg-emerald-500' },
        'ENV_003': { label: 'Dispatch Deionized Washdown', action: 'array_washdown', btnColor: 'bg-cyan-600 hover:bg-cyan-500' },
        'ELEC_004': { label: 'Service 33 kV Transformer', action: 'transformer_service', btnColor: 'bg-amber-600 hover:bg-amber-500' },
        'DRONE_005': { label: 'Launch Aerial Thermal Scan', action: 'thermal_drone_scan', btnColor: 'bg-purple-600 hover:bg-purple-500' },
      };

      container.innerHTML = workers.map(w => {
        const act = actionsMap[w.worker_id] || { label: 'Dispatch', action: 'general' };
        const isBusy = w.status === 'MAINTENANCE' || w.status === 'EMERGENCY_DISPATCH';
        const statusBadge = isBusy 
          ? '<span class="px-2 py-0.5 rounded-full text-[10px] font-bold bg-amber-500/20 text-amber-300 border border-amber-500/30 flex items-center gap-1"><span class="w-1.5 h-1.5 rounded-full bg-amber-400 live-dot"></span> ' + w.status + '</span>'
          : '<span class="px-2 py-0.5 rounded-full text-[10px] font-bold bg-emerald-500/20 text-emerald-300 border border-emerald-500/30 flex items-center gap-1"><span class="w-1.5 h-1.5 rounded-full bg-emerald-400"></span> ' + w.status + '</span>';

        const progressBar = w.active_work_order 
          ? `<div class="mt-2.5 pt-2 border-t border-slate-800">
               <div class="flex justify-between text-[11px] mb-1">
                 <span class="text-amber-400 font-mono font-bold">${w.active_work_order.title}</span>
                 <span class="font-mono text-cyan-400 font-bold">${Math.round(w.active_work_order.progress_pct)}%</span>
               </div>
               <div class="w-full bg-slate-800 h-1.5 rounded-full overflow-hidden">
                 <div class="bg-gradient-to-r from-amber-500 to-cyan-400 h-full rounded-full transition-all duration-500" style="width: ${w.active_work_order.progress_pct}%"></div>
               </div>
             </div>`
          : '';

        return `
          <div class="bg-slate-900/90 border border-slate-800 hover:border-slate-700/80 rounded-2xl p-5 shadow-xl flex flex-col justify-between transition group">
            <div>
              <div class="flex items-start justify-between gap-3 mb-3">
                <div class="flex items-center gap-3">
                  <div class="w-11 h-11 rounded-xl flex items-center justify-center font-bold text-white text-base shadow-md" style="background: ${w.avatar_color};">
                    ${w.name.split(' ').map(n=>n[0]).join('')}
                  </div>
                  <div>
                    <h4 class="font-bold text-white text-sm group-hover:text-cyan-300 transition">${w.name}</h4>
                    <p class="text-[11px] text-slate-400">${w.role}</p>
                  </div>
                </div>
                ${statusBadge}
              </div>

              <div class="space-y-1.5 text-xs text-slate-300 font-mono bg-slate-950/60 p-3 rounded-xl border border-slate-800/80">
                <div class="flex justify-between"><span class="text-slate-500">Station:</span> <span class="text-slate-200 font-medium">${w.station_name}</span></div>
                <div class="flex justify-between"><span class="text-slate-500">Tasks Completed:</span> <span class="text-emerald-400 font-bold">${w.completed_orders_count}</span></div>
                <div class="pt-1 text-[11px] text-slate-400 leading-relaxed border-t border-slate-800/60">${w.current_task}</div>
              </div>

              ${progressBar}
            </div>

            <div class="mt-4 pt-3 border-t border-slate-800 flex items-center justify-between gap-2">
              <button onclick="dispatchWorker('${w.worker_id}', '${act.action}')" ${isBusy ? 'disabled' : ''} class="w-full py-2 px-3 rounded-xl font-bold text-xs text-white shadow-md transition flex items-center justify-center gap-1.5 ${isBusy ? 'bg-slate-800 text-slate-500 cursor-not-allowed' : (act.btnColor || 'bg-blue-600 hover:bg-blue-500')}">
                <span>⚡</span> ${isBusy ? 'Executing Work Order...' : act.label}
              </button>
            </div>
          </div>
        `;
      }).join('');
    }

    function renderWorkOrders(active, completed) {
      const tbody = document.getElementById('crew-work-orders-table-body');
      const countEl = document.getElementById('crew-work-orders-count');
      if (!tbody) return;

      const all = [...active, ...completed];
      if (countEl) countEl.innerText = `${active.length} In-Progress • ${completed.length} Resolved`;

      if (all.length === 0) {
        tbody.innerHTML = '<tr><td colspan="6" class="text-center py-6 text-slate-500 font-mono">No active work orders. All arrays nominal.</td></tr>';
        return;
      }

      tbody.innerHTML = all.map(wo => {
        const isDone = wo.status === 'COMPLETED';
        const badge = isDone 
          ? '<span class="px-2 py-0.5 rounded bg-emerald-500/20 text-emerald-300 font-bold text-[10px]">RESOLVED</span>'
          : `<span class="px-2 py-0.5 rounded bg-amber-500/20 text-amber-300 font-bold text-[10px]">${Math.round(wo.progress_pct)}% ACTIVE</span>`;

        return `
          <tr class="hover:bg-slate-800/40 transition">
            <td class="py-2.5 px-3 font-mono font-bold text-cyan-400">${wo.order_id}</td>
            <td class="py-2.5 px-3 font-medium text-slate-200">${wo.assigned_to}</td>
            <td class="py-2.5 px-3 text-slate-300">${wo.title}</td>
            <td class="py-2.5 px-3 font-mono text-slate-400">${wo.target_asset}</td>
            <td class="py-2.5 px-3"><span class="font-bold text-[10px] ${wo.priority === 'CRITICAL' ? 'text-rose-400' : 'text-amber-400'}">${wo.priority}</span></td>
            <td class="py-2.5 px-3">${badge}</td>
          </tr>
        `;
      }).join('');
    }

    async function dispatchWorker(workerId, action) {
      try {
        const res = await fetch(`/api/personnel/dispatch?worker_id=${workerId}&action=${action}`, { method: 'POST' });
        if (!res.ok) throw new Error('Dispatch failed');
        pollCrewData();
      } catch (err) {
        console.warn('Manual dispatch error:', err);
      }
    }
'''

# Insert crew JS code right before DOMContentLoaded
content = content.replace("    // --- Initialization ---\n    window.addEventListener('DOMContentLoaded', () => {", crew_js_code + "\n    // --- Initialization ---\n    window.addEventListener('DOMContentLoaded', () => {")

# Register pollCrewData in DOMContentLoaded
old_init_block = """    window.addEventListener('DOMContentLoaded', () => {
      init3D();
      connectWebSockets();
      checkPipelineHealth();
      setInterval(checkPipelineHealth, 2500);
      setInterval(pollMLData, 3000);
      pollMLData();
    });"""

new_init_block = """    window.addEventListener('DOMContentLoaded', () => {
      init3D();
      connectWebSockets();
      checkPipelineHealth();
      setInterval(checkPipelineHealth, 2500);
      setInterval(pollMLData, 3000);
      pollMLData();
      setInterval(pollCrewData, 2500);
      pollCrewData();
    });"""

assert old_init_block in content, "Could not find init block in index.html"
content = content.replace(old_init_block, new_init_block, 1)

html_path.write_text(content, encoding="utf-8")
print("Successfully integrated 5 personnel into 3D simulation and operations UI!")
