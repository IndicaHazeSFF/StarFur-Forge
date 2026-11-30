# Murr animation and puppet workflow

Living production checklist for the StarFur apartment and, later, the desktop resident. Art is produced in the sprite chat; this file keeps the shared brief, layer requirements, and acceptance status. The Sativa sample kit is a technical reference for registration, pivots, draw order and underlaps, not an imported asset pack. The shipped Murr sprite remains the identity reference unless Roger approves a replacement.

**Current production state (2026-11-29):** Roger approved fur-base v1 and passed the standalone preview check. The separate clean-head fit study is **Draft**, not registered production art. The clothed master, registered hair overlays, actual rig and all motion clips are still **Planned**. The apartment's stock PNG and tested idle/resting/reading cues are unchanged.

## 1. Body master and first wardrobe

| Work item | Status | Deliverable / acceptance |
| --- | --- | --- |
| Neutral front three-quarter master | Planned | Full silhouette and stable proportions, markings, palette, head/muzzle shape and tail volume. Roger approves at actual apartment size. |
| Smooth fursuit-style rig base | Art approved | Fur-base v1 is the approved likeness and silhouette reference. No cutouts or rig yet; retain the approved head, proportions, markings and tail through edge cleanup and garment fitting. Normal exports remain clothed. |
| First outfit: camisole and panties | Planned | Separate fitted overlays with opaque backing, matching the approved silhouette. Keep both garments on in every initial pose. Check front, side and back coverage and plausible fabric folds during motion. |
| First rig and flattened fallback | Planned | Preview a blink and restrained breath without exposing seam gaps, shifting the feet or making the garment drift. Export a transparent static composite on the same canvas. |

Use the **smooth fursuit-style base first**. It is a rigging guide, not a separate wardrobe state or a required public export. Extend hidden fur/fabric only far enough to cover articulation seams. If the guide is impractical to export separately, keep the same landmarks and pivots in the layered clothed master. No removable clothing or alternate coverage states are needed.

| Garment | Required parts and binding | Pose / direction checks |
| --- | --- | --- |
| Camisole | Near/far strap anchors follow their shoulders; the main front deforms over both bust controls; the lower panel/hem follows the abdomen. Keep a shared front panel or continuous backing under the split. | Strap ends stay attached, and the fabric spans both sides like one garment: no visible center split, duplicated highlights or sliding trim. Check inhale and exhale, seated lean and reaching. Refit for seated poses instead of stretching the standing pieces. |
| Panties | Opaque front/back silhouette and waistband on pelvis; add overlapping hip-edge pieces only if needed to follow thighs. Where the tail joins, author a stable, covered seam and consistent tail draw order. | No hip seam gaps when a leg swings; seated back and side views stay covered. Garment silhouette and trim match from every angle. |

Dress each pose from its approved clothed master first. Cut fitted garment pieces from that reference; do not build outfits by layering whole-body PNGs over one another. Use case-specific occlusion, not changes to body proportions, to hide covered parts.

## 2. Shared layer vocabulary

The short layer IDs in the animation checklist refer to these bundles. A static fallback can use fewer separations; a finished animated clip must have the required ones for its specific motion. Don't build a 29-layer rig just to validate a blink.

| ID | Parts and attachment |
| --- | --- |
| **B — body** | Pelvis/root; stable ribcage/upper-torso backing; abdomen; separate shoulder/clavicle and near/far bust controls under ribcage; neck under head. Near/far upper arms follow their shoulder anchors; thighs, shins and feet follow pelvis. Leave hidden overlap beneath shoulder, collar, elbow, waist, neck, hip and knee joins. |
| **F — face** | Head with muzzle/ears. Each visible eye gets a fixed opening/white, a clipped iris-and-pupil layer, and lid/lash layers for open, part-closed and closed poses; reserve a separate catchlight if needed. Register near/far eyes for each facing. Ear base/tip only where animated, and mouth shapes later. Do not slide front-view eyes or muzzle onto the wrong angle. |
| **T — tail** | Long, full, fluffy silhouette anchored at the pelvis. Aim for 6–8 bend joints beyond the root for the finished rig, starting with fewer active bends for the first proof. Use a smooth deforming strip or overlapping, irregular fur cutouts so more joints do not mean more visible seams. |
| **H — hair** | Keep the swappable hair separate from the clean head/base; don't bake the current hair into the rig. Retain the approved current style as one overlay and author the lavender ponytail as an optional second overlay. Keep the face and ears registered. Ponytail tie/root attaches to the head; the long hair mass has roughly 4–6 bend joints and authored near/far draw order. |
| **C — clothes** | Camisole panels driven by shoulders, bust and abdomen; panties front/back/waistband on pelvis, with pose-specific refits. Body backing stays opaque; material details follow their local garment deformation. |
| **P — prop** | Book, cup or other authored prop as its own layer with named grip points; far paw behind it, near paw/individual fingers in front where needed. |
| **S — scene contact** | Foot/seat/interaction anchors plus optional ground shadow. Chair/desk occluders belong to the room asset, not Murr's body. |

Aim for flat transparent layers with consistent straight alpha. Fix underlaps at the moving joint, not by feathering all edges. Use existing accepted parts where the view and silhouette match; author missing surfaces and seam inserts where they do not.

### Idle breathing and small motion

- **One breath, separate controls.** Hold the feet, pelvis and torso root steady. On inhale, the shoulders lift a touch and the bust rises with them on its own local control, not as a child of a shoulder and not as a whole upper-torso translation. On exhale, let the bust settle slightly more softly than the shoulders. The abdomen expands a little on its own. The neck/head remain nearly still; don't pass the entire breath lift up to the ears.
- **Split the bust near/far along the centerline.** Start with a mostly vertical split along the projected sternum. In a three-quarter pose it may slant with the form; place the hidden join where it blends naturally, not where it would carve a visible seam. Pin the inner attachments to the ribcage. Drive both halves from the same breath, using a small outward shape change as well as lift so the silhouette fills slightly on inhale and returns on exhale. The far side should expand less on screen because of foreshortening. Prefer two independently weighted regions on one continuous surface; if using two cutouts, overlap them over opaque backing. No independent bounce, wholesale scale-up, or gap at the center.
- **Keep it connected.** Motion is small, smooth and shared in phase, with slight easing differences rather than a second bounce. Preserve the underarm, neckline and waist silhouette. The upper arms inherit only a small amount of shoulder motion; a resting paw or paw holding a book keeps its contact. For seated variants the pelvis stays on the seat anchor, not the standing foot anchor.
- **Check the two extremes and the loop join.** Inspect neutral, inhale and exhale at apartment scale, then zoom in for strap drift, double outlines or underlap gaps. If the first thing you notice is the chest moving, dial the travel back. Breathing should read as one quiet whole-body action even though the rig drives it in pieces. Blink, an occasional ear flick, tail drift and a small gaze shift are independent accents; don't fire them all on every breath.

### Eye layers and idle gaze

- **Per eye, for each visible facing:** lock the socket, white and eye opening to the head. Move iris and pupil together behind the opening mask; layer lids and lashes in front. Keep brow and cheek art independent of gaze. Catchlights should stay consistent with the light and vanish under closed lids. The far eye gets its own smaller movement bounds; don't mirror a whole eye layer onto the near side.
- **Glances, not roaming pupils.** Pick one shared authored gaze target and project it into both eye masks, adjusted for the facing. Start with long comfortable holds, quick tiny glances and a soft settle. Vary when and where she glances using bounded, seedable presentation timing. Don't roll a different target for each eye, wobble continuously, or sync every blink to a breath. In reading, glance between a few points on the book; in idle, use a small set of points in the scene. These are authored targets, not eye contact detection, cursor tracking or surveillance.
- **First proof:** hold center, glance briefly to a nearby point, hold, blink, return to neutral. Inspect at apartment size and zoom: both eyes agree, green irises keep their shape, pupils never escape the masks, and no irises or glints leak through a closed blink. Reduce or skip incidental glances when paused, hidden or in reduced-motion mode; supply a static neutral or pose-appropriate gaze fallback when eye layers are absent.

### Tail and hairstyle proofs

- **Tail:** keep the base attached at the pelvis while bends travel gently toward the tip. Give the distal fur a little delay on starts, stops and turns; ease out rather than whipping back. Keep a broad, continuous fluffy mass, with no pinching at bends or separated rings. Use a pose-specific curl or drape for the chair and reading pose. Check rear and side views, tail/leg crossings, chair occlusion and the longest visible sweep; include that sweep in the art bounds, not in a desktop click target.
- **Hair:** try one **long lavender ponytail** beside the existing hairstyle on the same head/ear silhouette. Compare neutral and small turn previews from front three-quarter, profile and rear three-quarter before deciding. Keep the tie planted; larger changes travel down the length to a soft, weighted settle. Separate the head cap, tie and ponytail mass so the head can turn without moving the roots or face. Author the layer order where hair passes behind an ear, near the shoulder or against the chair; avoid turning it into a second tail. Keep the ponytail optional until Roger picks the silhouette; don't replicate it across all eight facings or cut a full outfit around it yet.

## 3. Animation checklist

**Status:** Planned → Draft → Art approved → Integrated → Completed. Use **Blocked** when a prerequisite is missing. Mark an animation **Completed** only when the intended poses/facings and layer requirements are verified, automated checks pass where applicable, and Roger accepts the rendered result at real scale. Record partial facing coverage or a static-only pass separately. `—` below means no art/acceptance evidence yet.

| ID / animation | Required layers and motion notes | Status / evidence |
| --- | --- | --- |
| A01 Standing idle | B stable torso/root, independent shoulders and abdomen, near/far bust controls with subtle lift and expansion; F head and eyes; C straps/front/hem driven separately. Check the center join, stable anchors and no fabric drift; neutral flat composite first. | Planned / — |
| A02 Blink and gaze | F fixed sockets, separate iris/pupil and lid/lash layers per visible eye; optional separate catchlight. Shared authored gaze target, varied holds and blinks, per-view limits, neutral fallback. | Planned / — |
| A03 Ear twitch and tail sway | F ears if independently rigged, T long fluffy articulated chain, B/C stable base. Test soft lag, silhouette continuity, near/far overlap and tail clearance while seated. | Planned / — |
| A04 Standing shift / stretch | B chest, hips and weight-bearing legs, F/T/C; avoid sliding planted paws. Author a different master for extreme stretches. | Planned / — |
| A05 Resting hold | Authored seated/reclined B/F/T/C plus S seat contact; small breathing and blink only. Foreshortened legs and fabric need their own drawing. Static fallback acceptable while motion is unfinished. | Planned / — |
| A06 Sit down / stand up | B/F/T/C/S plus dedicated in-between silhouette(s) and chair occlusion; test the transition in both directions. Use a simple cut at the anchor until the motion is approved. | Planned / — |
| A07 Reading hold | Seated B/F/T/C, P book with front/back cover or spreads, separate near paw and far paw, S seat. Eyes point toward the page; do not swing the book when she breathes. | Planned / — |
| A08 Reading accents / page turn | A07 plus a separate moving page and the turning paw. One authored turn with a stable grip, then ease back to A07. Later optional glance up; no implication she saw or read user content. | Planned / — |
| A09 Working / desk pose | Pose-specific B/F/C + P tool or notebook + S desk contact/occlusion, T if visible. Start with a quiet hold; add a small hand loop only after alignment. Not evidence that a job ran. | Planned / — |
| A10 Waiting / thinking / reviewing / planning | A01 layers plus optional F gaze/head tilt, near paw if used. One subtle reusable attentiveness overlay is enough initially; hold if no accepted art. Do not equate cue with thoughts or provider health. | Planned / — |
| A11 Greeting / chatting | B/F/C, separate near forearm/paw for wave; T optional. Start with one wave or head turn and settle back to idle. Mouth shapes and speech sync deferred; non-speaking cues still work. | Planned / — |
| A12 Adventure / roleplay appearance | B/F/T/C and any explicitly supplied pose/prop. Reuse quiet attention or static art first. Separate story/roleplay cues do not move the apartment resident or fabricate outcomes. | Planned / — |
| A13 Walk loop | Direction-specific B/F/T/C/S, H only if chosen; split near/far legs and arms, planted contact and passing silhouettes. Tail and hair trail turns subtly. Movement drives cadence; avoid foot skating and never rotate a frontal torso to fake a back view. | Planned / — |
| A14 Walk start / stop / turn in place | A01/A13-compatible anchors and directional B/F/T/C. Short start/stop and settle; preserve left/right step phase when appropriate. Use safe direction changes before authored turns. | Planned / — |
| A15 Look at window / use an apartment object | Existing walking/turning followed by one authored B/F/T/C + P/S pose at a named anchor; use explicit reach range and far/near occlusion. No real window, application, or screen observation. | Planned / — |
| A16 Sleep / wake | Separate lying/rest master with B/F/T/C/S, closed eyes and slow subtle breathing; optional transition only after stable pose. No forced interaction or assumed biological needs. | Planned / — |
| A17 Offline / error fallback | Static stock or generic neutral composite, no unique rig required. Preserve HUD health independently of expression; no invented progress if the provider is unavailable. | Planned / — |
| A18 Hair turn-and-settle proof | H optional lavender ponytail candidate, F fixed head/ears, B shoulder clearance. Compare with existing style, inspect tie stability and ear/shoulder/seat overlap, then decide whether to expand. | Planned / hairstyle unselected |

Runtime states may share an animation. Silence or no cue means return to the ordinary resident pose (or the current explicit action), not show a blank character or schedule a follow-up. Skip optional accents when reduced motion is enabled, paused, hidden, or not visible. Cross-pose fades are presentation-only, short, and optional; they never simulate a completed action.

## 4. Eight facings, movement, and the isometric apartment

- **Common facing ID:** N, NE, E, SE, S, SW, W, NW refer to *screen-projected* heading, not the character's left/right anatomy or a room-grid axis. On screen, x increases right and y down. The renderer bins smooth motion into the nearest heading; use a small dead zone/hysteresis to prevent chatter at boundaries and retain facing at a stop. Do not snap the feet or destination to a heading bucket.
- **Asset order:** prototype the chosen neutral three-quarter, then a profile and a back three-quarter walk. Approve those silhouettes before filling all eight. Near and far limbs are named per facing but anatomical left/right must stay documented. Mirror only if markings, light, garment details, tail and props agree; recompute mirrored pivots, handedness and draw order. Missing facings use a nearby approved facing or static neutral rather than a guess at hidden anatomy. Do not make eight reading poses before navigation works.
- **Apartment:** paths use room-floor coordinates and furniture footprints. A fixed orthographic/isometric camera maps that floor into screen space; choose facing after projecting the walk vector. Use the feet to align the sprite to the ground and depth-sort simple items; author furniture occluders for overlaps that foot-depth alone cannot resolve. Walking targets named spots. The reading chair has a seat anchor, facing and approach/exit marker; stop, align, transition, then read. Never switch anchors mid-stride.
- **Desktop:** reuse eight visual facings with direct desktop x/y motion in logical pixels. Keep feet inside the permitted work area across scale/DPI changes and fall back safely when a display disappears. Do not assume a rendered desktop pass can inspect or interact with other applications. Respect click-through, focus and game-safe restrictions; desktop overlays and user acceptance remain separate milestones.
- **First navigation proof (Planned):** doorway → pass partly behind chair → turn → sit → hold book. Verify planted feet, correct facing/depth, seat registration and fallback if the seated book pose is absent. The prototype can use paths and named positions without a full routing engine. A future 3D renderer should consume the same high-level destination and activity, not require a new Core state model.

## 5. Export and integration contract (proposed, no schema accepted yet)

Use a versioned art bundle with:

1. **Approved masters**: layered editable files kept in the art workspace; neutral and per-pose flat transparent PNGs for review and missing-rig fallback. Use one logical art canvas after approving the crop; **512×768** is a reference starting point, not a forced engine resolution. Keep clear space for ears and tail. Use a per-view foot anchor and per-pose seat/prop anchors where needed.
2. **Registered and cropped layers**: registered PNGs align at origin for manual preview; cropped PNGs with bounding rectangles and local pivots drive the renderer. Use one offset convention. Never apply the same registration twice or rotate a full registration canvas about its center. Preserve edge alpha and retain approved flat composites for comparison.
3. **Declarative rig metadata**: version, persona/art revision, view/pose ID, canvas, rest rect, parent/bone, pivot in logical and crop coordinates, layer order, hidden flags and blend mode, foot/seat/grip anchors, optional clip timing and easing. No scripts or paths outside the bundle. Keep provenance (including art reference, permitted use and approved revision) alongside the handoff.
4. **Review previews**: neutral composite, widest planned motion overlaps, pose transition storyboard, and small/normal/large-size captures. Compare dark/light or checkerboard backgrounds. Tooling should check missing parts, invalid hierarchy, rect/crop dimensions, stable pivots/anchors, layer ties and transparency; Roger checks likeness, comfort and seam quality in motion.

StarFur's approved action/presentation vocabulary stays the interface. The renderer picks an approved clip or a static fallback; it cannot set persona, choose a permission, schedule work or write memory. Existing public route remains stock-art-only. New assets need a separately reviewed serving policy before publication; do not install the sample ZIP, port its Lua/C# scripts, or replace the pinned PNG in this planning slice. A future 2D or 3D renderer owns transforms, navigation interpolation and occlusion, not canonical state.

**Standalone art preview v1:** open [the workbench in Murr's folder](Assets/Murr/Preview/murr-preview.html) and choose the [approved PNG](Assets/Murr/Review/murr-fur-rig-base-v1.png). The old preview path links here. Use light/dark/checkerboard, 140/280/560 px canvas-height presets and the adjustable foot guide. For the approved flat still, leave the clean-head checkbox off. Future clean-head art and current-hair/ponytail overlays must share exactly the same canvas dimensions and origin. The preview never removes hair, edits files, saves calibration or uploads anything. Roger confirmed the standalone preview works and six relocated-path tests passed. Real hairstyle swapping waits on registered art. Rig pivot and breath/blink previews and an isometric depth fixture are later.

## 6. Build order and progress log

1. **Next art handoff:** one clothed three-quarter master, stable foot anchor, flat composite, eyes and independent shoulder/bust/abdomen controls (A01–A02). Approve identity and small-size readability. Compare the optional ponytail silhouette before multiplying views.
2. **First usable apartment set:** ready-to-render idle, resting and reading stills, then the small movement layers (A03, A05, A07). Deliver a seat anchor and separate book/paw before asking for a page turn.
3. **Navigation:** prototype a few directional walks, test anchor/depth and seat transition, then complete eight facings. Verify unlike headings and stop frames rather than duplicating the same walk from eight views.
4. **Personality polish:** add page turn, gaze, small gestures and desk/sleep poses as the room and controls make them useful. Keep new costumes, voice sync, 3D conversion and more elaborate motion back until the basic clips are accepted.

Update the matching row as work moves stages. Add a short evidence entry with date, clip ID, revision, facings done, preview/test, Roger's acceptance if applicable, and the next dependency. Preserve known limitations instead of silently calling a draft complete.

| Date | Item | Result / next dependency |
| --- | --- | --- |
| 2026-11-29 | Workflow v1 | Checklist and technical handoff written; no animation marked complete. Next: approve the clothed three-quarter neutral master and its first blink/breath preview. |
| 2026-11-29 | Rig refinement | Fursuit-style base is the primary guide; independent breath layers and a multi-joint fluffy tail specified. Lavender ponytail is an optional proof, not approved style. No art or clip completed. |
| 2026-11-29 | Breathing split — Planned | Specify near/far bust controls with a hidden centerline join and slight outward expansion in A01. Validate under the continuous camisole at apartment scale before approving the breath clip. |
| 2026-11-29 | Layered gaze — Planned | Specify separate eye layers and coordinated, varied glances and blinks in A02, without live input tracking. First proof is a short look-and-blink cycle. |
| 2026-11-29 | Fur rig base v1 — Art approved | Roger confirmed this is Murr and selected the still as the base reference. Preserve likeness; resolve alpha edges and paw/tail overlap before cutting layers. Keep the current hairstyle and ponytail as alternatives, not part of the body export. No animation or runtime asset approved. |
| 2026-11-29 | Standalone preview v1 | Roger reported the offline preview works. Relocated the workbench under Murr and retained a link at the old location; six automated checks passed. Actual hair overlay acceptance remains pending. |
| 2026-11-29 | Clean-head fit study v1 — Draft | Reconstructed fur beneath the current hair as a guide. Same 916×1717 RGBA canvas, but sampled body pixels changed away from the head, so do not use it as a registered base. Next: transfer only the missing head/neck fur onto a copy of the approved source and register real hair overlays. |

### Fur rig base v1 provenance and review

Generated with built-in imagegen using the shipped `Assets/Murr/Murr_S_Idle.png` as the identity and rendering reference. The [approved likeness reference](Assets/Murr/Review/murr-fur-rig-base-v1.png) has SHA-256 `623e7846603a9b586ff6bf62cb9d6620ad190c9282c54e644ab918fe932f379b`. Review asset only; not served. Alpha was verified. Face and tail silhouette read clearly, but the far shoulder is partly hidden and the near paw overlaps the tail base. Author hidden overlap separately and check the colored fringe before cutting layers.

The [clean-head fit study](Assets/Murr/Review/murr-clean-head-v1-draft.png) has SHA-256 `cd1d849f442384a2429ac66a8b9fb651bff5ee21a2a1ed4193b87136479a9d20`. Built-in imagegen was asked to remove only the swappable lavender locks and reconstruct the short fox fur while preserving pose, face, markings and canvas. Same dimensions do not establish pixel registration: the body also changed. Use this as a paint reference for hidden head/neck fur, not as a replacement for the approved source.

<details>
<summary>Exact clean-head fit study prompt</summary>

Use case: precise-object-edit for a game character rig. Image 1 is the edit target: Roger's approved three-quarter StarFur Murr base. Change only her long styled lavender scalp hair: remove the swappable locks and reconstruct the short natural lavender fox fur under them, including the back of the head and the small strips of neck and shoulders previously covered. The result should be a neutral clean-head underlay on which both hairstyles can later be composited, not a new hairstyle, not a human bald scalp. Preserve the exact green eyes and pupil positions, brows, nose, soft muzzle and smile, cheek fur, head and ear placement/shapes, ear inner fur, neck angle and cream markings. Preserve the same body silhouette and gentle three-quarter pose, feet, paws, fluffy cream-tipped tail, purples, fur rendering, framing, scale and pixel registration; keep untouched areas unchanged. Keep the figure fully and opaquely fur-covered like the approved fursuit-style study, with simplified non-explicit surfaces. Do not redraw the body or change the viewpoint, expression, outlines, proportions or lighting. Keep the same portrait canvas and true transparent alpha around the entire character; no backdrop, shadows, guides, accessories, text, or checker pattern. Return one whole-body clean-head underlay draft.

</details>

<details>
<summary>Exact v1 generation prompt</summary>

Use case: identity-preserve character concept. Image 1 is the shipped StarFur Murr sprite: identity, markings and rendering reference. Make a single full-body neutral three-quarter standing rig-base study of the same adult fictional anthropomorphic purple fox, with a gentle 25–30 degree turn, near and far shoulders and limbs readable. This is an artist's fully fur-covered fursuit/mannequin construction guide, with continuous dense opaque purple and cream fur and simplified mascot surfaces across chest and pelvis, no skin or explicit anatomical detail, no costume or garment seams. Preserve Murr's exact look: same soft face and green eyes, large upright ears, existing tousled lavender hair, cream muzzle/chest, dark violet stripes on upper arms and thighs, paw feet and black claws, exceptionally long luxurious bushy purple tail with a broad cream tip. Natural torso, ribcage, shoulder, elbow, wrist, pelvis, knee and ankle volumes for future rigging; keep near and far limbs relaxed and slightly separated from the body, feet planted and neutral, no exaggerated curves or pin-up posing. Let most of the tail silhouette read beside the legs, leave clear air around tail tip, ears and paws. Retain the softly shaded illustrated game sprite finish and palette, readable at small avatar size. Portrait framing, single centered figure, completely in frame with generous transparent margins, truly transparent alpha background. No text, labels, guides, grid, props, shadow, outline glow or alternate views. This is a draft to inspect before creating clothed or layered exports, not final production art.

</details>
