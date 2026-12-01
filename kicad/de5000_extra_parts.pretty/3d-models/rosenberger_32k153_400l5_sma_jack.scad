// ============================================================================
// Parametric Vertical Through-Hole SMA Jack (Female) - 6.35 mm Post Spacing
// Modeled after Rosenberger 32K153-400L5 / 32K153-400E3 (obsolete)
// Units: millimeters (mm) | Origin (0, 0, 0): Center contact axis at PCB top
//
// Features:
//   - True helical 1/4-36 UNS-2A external threads (6 turns)
//   - Narrowed upper cylindrical nose above threads (< minor diameter)
//   - Four 1.40 mm diameter round ground posts on a 6.35 mm x 6.35 mm grid
//   - 0.30 mm diameter center contact pin
//
// Tip: To export a STEP file, open this .scad in FreeCAD (OpenSCAD Workbench
// or direct import) and export as STEP (.stp/.step). Set show_threads = false
// for a lighter, faster-exporting solid.
// ============================================================================

// --- User-Adjustable Parameters (mm) ---
post_spacing          = 6.35;   // Center-to-center spacing of 4 ground posts
post_dia              = 1.40;   // Round ground post diameter
post_is_round         = true;   // True for round ground posts
post_length           = 3.2;   // Ground post length below PCB (z < 0)

center_pin_dia        = 0.30;   // Center contact diameter (PCB pin)
center_pin_length     = 3.2;   // Center contact length below PCB (z < 0)

base_size             = 9.50;   // Square mounting flange width/depth
base_height           = 1.65;   // Square mounting flange thickness
base_corner_chamfer   = 1.20;   // Corner chamfer
standoff_height       = 0.00;   // Optional standoff lip under flange (0 = flush)

total_height          = 9.5;   // Total height above PCB (z > 0)
collar_dia            = 5.5;   // Smooth lower collar diameter above base
collar_height         = 3.3;   // Smooth lower collar height above base

thread_turns          = 6;      // Number of 1/4-36 UNS thread turns
top_nose_dia          = 5.20;   // Upper barrel diameter above threads (< minor dia)

// --- Standard SMA Interface Dimensions (IEC 60169-15 / MIL-STD-348) ---
sma_thread_major_dia  = 6.35;   // 1/4-36 UNS-2A major diameter
sma_thread_pitch      = 0.706;  // 36 TPI = 25.4 / 36 mm
sma_thread_depth      = 0.38;   // Thread radial depth
sma_barrel_bore_dia   = 4.59;   // Inner bore of outer conductor shell
ptfe_dia              = 4.12;   // PTFE dielectric outer diameter
ptfe_bore_dia         = 1.30;   // Bore for female center contact
contact_od            = 1.27;   // Female center contact outer diameter
contact_id            = 0.92;   // Female center contact mating bore

// --- Rendering & Detail Options ---
show_threads          = true;   // True helical 1/4-36 UNS threads
thread_steps_per_turn = 36;     // Angular resolution for helical sweep
$fn                   = 64;     // Smoothness for cylinders
eps                   = 0.02;   // Small overlap to avoid coplanar boolean faces

// Derived heights and diameters
sma_thread_minor_dia  = sma_thread_major_dia - 2 * sma_thread_depth; // 5.59 mm
thread_section_start  = base_height + collar_height;
thread_section_height = thread_turns * sma_thread_pitch;             // 6 * 0.706 = 4.236 mm
top_nose_start        = thread_section_start + thread_section_height;
top_nose_height       = max(0, total_height - top_nose_start);

// ============================================================================
// Modules
// ============================================================================

module chamfered_square_base(size, h, c) {
    s = size / 2;
    linear_extrude(height = h) {
        polygon(points = [
            [-s + c, -s], [ s - c, -s],
            [ s, -s + c], [ s,  s - c],
            [ s - c,  s], [-s + c,  s],
            [-s,  s - c], [-s, -s + c]
        ]);
    }
}

module ground_post(d, len, is_round) {
    if (is_round) {
        cylinder(d = d, h = len + eps);
    } else {
        translate([-d / 2, -d / 2, 0])
            cube([d, d, len + eps]);
    }
}

module helical_thread_ridge(major_dia, minor_dia, pitch, turns, steps_per_turn) {
    r_outer     = major_dia / 2;
    r_inner     = minor_dia / 2 - 0.08; // Embed slightly into minor-dia core
    half_base   = pitch * 0.42;         // < 0.5*pitch so adjacent turns never touch
    height      = turns * pitch;
    sweep_turns = turns + 2;            // Extra lead-in/out turn, trimmed cleanly
    total_steps = sweep_turns * steps_per_turn;

    points = [
        for (i = [0 : total_steps])
            let (
                ang = i * 360 / steps_per_turn,
                zc  = (i / steps_per_turn - 1) * pitch
            )
            each [
                [r_inner * cos(ang), r_inner * sin(ang), zc - half_base],
                [r_outer * cos(ang), r_outer * sin(ang), zc],
                [r_inner * cos(ang), r_inner * sin(ang), zc + half_base]
            ]
    ];

    faces = concat(
        // Start cap
        [[0, 2, 1]],
        // Swept faces
        [
            for (i = [0 : total_steps - 1])
                let (b = 3 * i, n = 3 * (i + 1))
                each [
                    [b + 0, b + 1, n + 1],
                    [b + 0, n + 1, n + 0],
                    [b + 1, b + 2, n + 2],
                    [b + 1, n + 2, n + 1],
                    [b + 2, b + 0, n + 0],
                    [b + 2, n + 0, n + 2]
                ]
        ],
        // End cap
        [[3 * total_steps + 0, 3 * total_steps + 1, 3 * total_steps + 2]]
    );

    intersection() {
        polyhedron(points = points, faces = faces, convexity = 10);
        cylinder(d = major_dia + 0.1, h = height);
    }
}

module sma_outer_body() {
    color("Gold") {
        union() {
            // 1. Square mounting base
            translate([0, 0, standoff_height])
                chamfered_square_base(base_size, base_height, base_corner_chamfer);

            // 2. Optional standoff pad
            if (standoff_height > 0) {
                cylinder(d = collar_dia, h = standoff_height + eps);
            }

            // 3. Four 1.40 mm round through-hole ground posts on 6.35 mm grid
            for (sx = [-1, 1], sy = [-1, 1]) {
                translate([sx * post_spacing / 2, sy * post_spacing / 2, -post_length])
                    ground_post(post_dia, post_length + standoff_height, post_is_round);
            }

            // 4. Lower collar + 6-turn helical threads + narrowed upper nose
            difference() {
                union() {
                    // Smooth lower collar
                    translate([0, 0, base_height + standoff_height - eps])
                        cylinder(d = collar_dia, h = collar_height + eps);

                    // 6-turn threaded section
                    if (show_threads) {
                        translate([0, 0, thread_section_start + standoff_height - eps])
                            cylinder(d = sma_thread_minor_dia, h = thread_section_height + eps);

                        translate([0, 0, thread_section_start + standoff_height])
                            helical_thread_ridge(
                                sma_thread_major_dia,
                                sma_thread_minor_dia,
                                sma_thread_pitch,
                                thread_turns,
                                thread_steps_per_turn
                            );
                    } else {
                        translate([0, 0, thread_section_start + standoff_height - eps])
                            cylinder(d = sma_thread_major_dia, h = thread_section_height + eps);
                    }

                    // Narrowed upper cylindrical nose above the threads (< minor dia)
                    if (top_nose_height > 0) {
                        translate([0, 0, top_nose_start + standoff_height - eps])
                            cylinder(d = top_nose_dia, h = top_nose_height + eps);
                    }
                }

                // Inner coaxial bore
                translate([0, 0, -eps])
                    cylinder(d = sma_barrel_bore_dia, h = total_height + standoff_height + 2 * eps);

                // Top mating bevel
                translate([0, 0, total_height + standoff_height - 0.30])
                    cylinder(d1 = sma_barrel_bore_dia, d2 = sma_barrel_bore_dia + 0.40, h = 0.30 + eps);
            }
        }
    }
}

module sma_dielectric() {
    // PTFE insulator seated inside barrel
    ptfe_height = total_height + standoff_height - 0.5;
    color("White") {
        difference() {
            translate([0, 0, 0.2])
                cylinder(d = ptfe_dia, h = ptfe_height - 0.2);

            // Center contact bore
            translate([0, 0, -eps])
                cylinder(d = ptfe_bore_dia, h = ptfe_height + 2 * eps);
        }
    }
}

module sma_center_contact() {
    // Gold-plated beryllium copper center contact + 0.30 mm PCB through-hole pin
    socket_height = total_height + standoff_height - 0.6;
    color("Goldenrod") {
        union() {
            // PCB through-hole signal pin (z < 0, 0.30 mm diameter)
            translate([0, 0, -center_pin_length])
                cylinder(d = center_pin_dia, h = center_pin_length + 0.5);

            // Female socket body inside dielectric
            difference() {
                cylinder(d = contact_od, h = socket_height);

                // Mating pin receptacle bore at top
                translate([0, 0, socket_height - 3.2])
                    cylinder(d = contact_id, h = 3.2 + eps);

                // Cross-slots for spring-finger grip
                for (ang = [0, 90]) {
                    rotate([0, 0, ang])
                        translate([-contact_od, -0.10, socket_height - 2.4])
                            cube([contact_od * 2, 0.20, 2.4 + eps]);
                }
            }
        }
    }
}

// ============================================================================
// Assembly
// ============================================================================
module rosenberger_32k153_sma_jack() {
    sma_outer_body();
    sma_dielectric();
    sma_center_contact();
}

rosenberger_32k153_sma_jack();
