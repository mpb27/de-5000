"""
Parametric STEP Generator for Vertical Through-Hole SMA Jack (6.35 mm Post Spacing)
Modeled after Rosenberger 32K153-400L5 / 32K153-400E3 (obsolete)

Generates a compact, multi-color B-Rep STEP file using CadQuery (OpenCASCADE).
Origin (0, 0, 0): Center contact axis at the PCB top surface.

Run in a temporary uv environment (no permanent install needed):
    uv run --with cadquery generate_sma_step.py
"""

import cadquery as cq

# --- User-Adjustable Parameters (mm) ---
OUTPUT_STEP = "rosenberger_32k153_400l5_sma_jack.step"

POST_SPACING = 6.35        # Center-to-center spacing of 4 round ground posts
POST_DIA = 1.40            # Round ground post diameter
POST_LENGTH = 3.20         # Ground post length below PCB (z < 0)

CENTER_PIN_DIA = 0.30      # Center contact PCB solder pin diameter
CENTER_PIN_LENGTH = 3.20   # Center contact length below PCB (z < 0)

BASE_SIZE = 9.50           # Square mounting flange width/depth
BASE_HEIGHT = 1.65         # Square mounting flange thickness
BASE_CHAMFER = 1.20        # Corner chamfer on square flange
STANDOFF_HEIGHT = 0.00     # Optional standoff lip under flange (0 = flush)

TOTAL_HEIGHT = 9.50        # Total height above PCB (z > 0)
COLLAR_DIA = 5.50          # Smooth lower collar diameter above base
COLLAR_HEIGHT = 3.30       # Smooth lower collar height above base

THREAD_TURNS = 6           # Number of 1/4-36 UNS thread turns
TOP_NOSE_DIA = 5.20        # Upper barrel diameter above threads (< minor dia)

# --- Standard SMA Interface Dimensions (IEC 60169-15 / MIL-STD-348) ---
SMA_THREAD_MAJOR_DIA = 6.35
SMA_THREAD_PITCH = 0.706   # 36 TPI = 25.4 / 36 mm
SMA_THREAD_DEPTH = 0.38
SMA_BARREL_BORE_DIA = 4.59
PTFE_DIA = 4.12
PTFE_BORE_DIA = 1.30
CONTACT_OD = 1.27
CONTACT_ID = 0.92

SHOW_THREADS = True        # True = B-Rep helical threads; False = smooth barrel

# Derived dimensions
SMA_THREAD_MINOR_DIA = SMA_THREAD_MAJOR_DIA - 2 * SMA_THREAD_DEPTH  # 5.59 mm
THREAD_START_Z = STANDOFF_HEIGHT + BASE_HEIGHT + COLLAR_HEIGHT      # 4.95 mm
THREAD_HEIGHT = THREAD_TURNS * SMA_THREAD_PITCH                     # 4.236 mm
NOSE_START_Z = THREAD_START_Z + THREAD_HEIGHT                       # 9.186 mm
NOSE_HEIGHT = max(0.0, STANDOFF_HEIGHT + TOTAL_HEIGHT - NOSE_START_Z)  # 0.314 mm


def build_helical_threads() -> cq.Workplane:
    """Build a solid helical thread ridge with tapered run-in and run-out."""
    r_in = SMA_THREAD_MINOR_DIA / 2 - 0.12
    r_out = SMA_THREAD_MAJOR_DIA / 2
    half_base = SMA_THREAD_PITCH * 0.42
    z_start = THREAD_START_Z + half_base
    sweep_h = max(SMA_THREAD_PITCH * 0.5, THREAD_HEIGHT - 2 * half_base)

    helix = cq.Wire.makeHelix(
        pitch=SMA_THREAD_PITCH,
        height=sweep_h,
        radius=r_in,
        center=(0, 0, z_start),
    )
    ridge = (
        cq.Workplane("XZ", origin=(0, 0, z_start))
        .polyline([(r_in, -half_base), (r_out, 0.0), (r_in, half_base)])
        .close()
        .sweep(path=helix, isFrenet=True)
    )

    # Taper the start and end of the thread smoothly into the minor-dia core
    taper_len = min(SMA_THREAD_PITCH * 0.75, sweep_h * 0.35)
    z_bot = z_start
    z_top = z_start + sweep_h
    r_env_min = SMA_THREAD_MINOR_DIA / 2 - 0.02
    r_env_max = r_out + 0.05

    bot_cone = (
        cq.Workplane("XY", origin=(0, 0, z_bot))
        .circle(r_env_min)
        .workplane(offset=taper_len)
        .circle(r_env_max)
        .loft()
    )
    mid_cyl = (
        cq.Workplane("XY", origin=(0, 0, z_bot + taper_len - 0.01))
        .circle(r_env_max)
        .extrude((z_top - taper_len) - (z_bot + taper_len) + 0.02)
    )
    top_cone = (
        cq.Workplane("XY", origin=(0, 0, z_top - taper_len))
        .circle(r_env_max)
        .workplane(offset=taper_len)
        .circle(r_env_min)
        .loft()
    )
    taper_env = bot_cone.union(mid_cyl).union(top_cone)

    try:
        tapered = ridge.intersect(taper_env, clean=False)
        if tapered.val().isValid() and tapered.val().Volume() > 0.1:
            return tapered
    except Exception:
        pass
    return ridge


def build_outer_body() -> tuple[cq.Workplane, cq.Workplane | None]:
    # 1. Chamfered square base flange
    base = (
        cq.Workplane("XY", origin=(0, 0, STANDOFF_HEIGHT))
        .rect(BASE_SIZE, BASE_SIZE)
        .extrude(BASE_HEIGHT)
        .edges("|Z")
        .chamfer(BASE_CHAMFER)
    )

    body = base

    # Optional standoff pad
    if STANDOFF_HEIGHT > 0:
        standoff = cq.Workplane("XY").circle(COLLAR_DIA / 2).extrude(STANDOFF_HEIGHT)
        body = body.union(standoff)

    # 2. Four 1.40 mm round ground posts on 6.35 mm x 6.35 mm grid
    half_p = POST_SPACING / 2
    post_pts = [
        (-half_p, -half_p),
        (half_p, -half_p),
        (half_p, half_p),
        (-half_p, half_p),
    ]
    posts = (
        cq.Workplane("XY", origin=(0, 0, -POST_LENGTH))
        .pushPoints(post_pts)
        .circle(POST_DIA / 2)
        .extrude(POST_LENGTH + STANDOFF_HEIGHT + 0.05)
    )
    body = body.union(posts)

    # 3. Smooth lower collar
    collar = (
        cq.Workplane("XY", origin=(0, 0, STANDOFF_HEIGHT + BASE_HEIGHT - 0.02))
        .circle(COLLAR_DIA / 2)
        .extrude(COLLAR_HEIGHT + 0.04)
    )
    body = body.union(collar)

    # 4. 6-turn helical threaded section
    extra_threads = None
    if SHOW_THREADS:
        core = (
            cq.Workplane("XY", origin=(0, 0, THREAD_START_Z - 0.02))
            .circle(SMA_THREAD_MINOR_DIA / 2)
            .extrude(THREAD_HEIGHT + 0.04)
        )
        body = body.union(core)

        threads = build_helical_threads()
        try:
            body_with_threads = body.union(threads, clean=False)
            if body_with_threads.val().Volume() > body.val().Volume() + 0.1:
                body = body_with_threads
            else:
                extra_threads = threads
        except Exception:
            extra_threads = threads
    else:
        barrel = (
            cq.Workplane("XY", origin=(0, 0, THREAD_START_Z - 0.02))
            .circle(SMA_THREAD_MAJOR_DIA / 2)
            .extrude(THREAD_HEIGHT + 0.04)
        )
        body = body.union(barrel)

    # 5. Narrowed upper nose above threads (< minor diameter)
    if NOSE_HEIGHT > 0:
        nose = (
            cq.Workplane("XY", origin=(0, 0, NOSE_START_Z - 0.02))
            .circle(TOP_NOSE_DIA / 2)
            .extrude(NOSE_HEIGHT + 0.02)
        )
        body = body.union(nose, clean=False)

    # 6. Inner coaxial bore + top mating bevel
    bore = (
        cq.Workplane("XY", origin=(0, 0, -0.02))
        .circle(SMA_BARREL_BORE_DIA / 2)
        .extrude(STANDOFF_HEIGHT + TOTAL_HEIGHT + 0.04)
    )
    body = body.cut(bore, clean=False)

    top_z = STANDOFF_HEIGHT + TOTAL_HEIGHT
    bevel = (
        cq.Workplane("XY", origin=(0, 0, top_z - 0.30))
        .circle(SMA_BARREL_BORE_DIA / 2)
        .workplane(offset=0.32)
        .circle(SMA_BARREL_BORE_DIA / 2 + 0.20)
        .loft()
    )
    body = body.cut(bevel, clean=False)
    return body, extra_threads


def build_dielectric() -> cq.Workplane:
    ptfe_h = STANDOFF_HEIGHT + TOTAL_HEIGHT - 0.50
    return (
        cq.Workplane("XY", origin=(0, 0, 0.20))
        .circle(PTFE_DIA / 2)
        .circle(PTFE_BORE_DIA / 2)
        .extrude(ptfe_h - 0.20)
    )


def build_center_contact() -> cq.Workplane:
    socket_h = STANDOFF_HEIGHT + TOTAL_HEIGHT - 0.60

    pin = (
        cq.Workplane("XY", origin=(0, 0, -CENTER_PIN_LENGTH))
        .circle(CENTER_PIN_DIA / 2)
        .extrude(CENTER_PIN_LENGTH + 0.50)
    )
    socket = (
        cq.Workplane("XY", origin=(0, 0, 0.0))
        .circle(CONTACT_OD / 2)
        .extrude(socket_h)
    )
    contact = socket.union(pin)

    bore = (
        cq.Workplane("XY", origin=(0, 0, socket_h - 3.20))
        .circle(CONTACT_ID / 2)
        .extrude(3.25)
    )
    contact = contact.cut(bore)

    slot_x = (
        cq.Workplane("XY", origin=(0, 0, socket_h - 2.40))
        .rect(CONTACT_OD * 2, 0.20)
        .extrude(2.45)
    )
    slot_y = (
        cq.Workplane("XY", origin=(0, 0, socket_h - 2.40))
        .rect(0.20, CONTACT_OD * 2)
        .extrude(2.45)
    )
    return contact.cut(slot_x).cut(slot_y)


def main() -> None:
    gold = cq.Color(0.83, 0.69, 0.22, 1.0)
    outer_body, extra_threads = build_outer_body()

    assy = cq.Assembly(name="Rosenberger_32K153_400L5")
    assy.add(outer_body, name="Outer_Body_Gold", color=gold)
    if extra_threads is not None:
        assy.add(extra_threads, name="Outer_Body_Threads_Gold", color=gold)
    assy.add(
        build_dielectric(),
        name="PTFE_Dielectric",
        color=cq.Color(0.95, 0.95, 0.95, 1.0),
    )
    assy.add(
        build_center_contact(),
        name="Center_Contact_Gold",
        color=cq.Color(0.85, 0.65, 0.13, 1.0),
    )
    assy.export(OUTPUT_STEP)
    print(f"Exported {OUTPUT_STEP}")


if __name__ == "__main__":
    main()