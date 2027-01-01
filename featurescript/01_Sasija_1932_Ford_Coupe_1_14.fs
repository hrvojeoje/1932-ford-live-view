FeatureScript 2549;
import(path : "onshape/std/common.fs", version : "2549.0");

/*
 * ============================================================================
 *  1932 Ford 3-Window Coupe Hot Rod (Mad Max) — Mjerilo 1:14
 *  Modul: 01_Sasija (Deuce Boxed Frame Rails + Crossmembers)
 *  Dokument: 1932_Ford_Coupe_1_14 (9c547b01feb4d54afb4d62b6)
 *  Workspace: 2e3ae6381f617e1023ac4d2a
 *
 *  ZAKLJUČANI KOORDINATNI SUSTAV (1:14):
 *    - Ishodište (0, 0, 0): prednji vrh šasije (gornja ravnina nosača)
 *    - +X: prema stražnjem kraju vozila  (0.0 .. 290.0 mm)
 *    - ±Y: lijevo / desno               (-34.0 .. +34.0 mm, širina 68.0 mm)
 *    - +Z: prema gore                   (glavni gabarit Z = -26.5 .. 0.0 mm)
 *    - Tlo: Z = -33.0 mm
 *    - Međuosovinski razmak (WB): 227.0 mm
 *        * Prednja osovina: X = 19.0 mm
 *        * Stražnja osovina: X = 246.0 mm
 *
 *  PRINT STANDARDI (Bambu Lab X1 Carbon, 0.4 mm mlaznica, 256x256 mm):
 *    - Minimalna debljina stijenke: >= 1.2 mm (ovdje 1.8 - 2.2 mm)
 *    - Tolerancija / zazor za pokretne dijelove: 0.25 mm
 * ============================================================================
 */

const FRAME_LENGTH_BOUNDS =
{
    (millimeter) : [100, 290, 500]
} as LengthBoundSpec;

const FRAME_WIDTH_BOUNDS =
{
    (millimeter) : [30, 68, 150]
} as LengthBoundSpec;

const FRAME_HEIGHT_BOUNDS =
{
    (millimeter) : [10, 26.5, 80]
} as LengthBoundSpec;

const AXLE_X_FRONT_BOUNDS =
{
    (millimeter) : [5, 19, 100]
} as LengthBoundSpec;

const AXLE_X_REAR_BOUNDS =
{
    (millimeter) : [120, 246, 350]
} as LengthBoundSpec;

const RAIL_WIDTH_BOUNDS =
{
    (millimeter) : [2, 5.2, 15]
} as LengthBoundSpec;

const WALL_THICK_BOUNDS =
{
    (millimeter) : [1.0, 1.8, 6]
} as LengthBoundSpec;

const CLEARANCE_BOUNDS =
{
    (millimeter) : [0.0, 0.25, 2.0]
} as LengthBoundSpec;

const FILLET_RADIUS_BOUNDS =
{
    (millimeter) : [0.1, 0.8, 3.0]
} as LengthBoundSpec;

annotation { "Feature Type Name" : "01_Sasija (1932 Ford 1:14)",
             "Feature Type Description" : "Parametarska Deuce šasija s prednjim i stražnjim kick-upom, križnim nosačima i K-memberom." }
export const buildChassis1932 = defineFeature(function(context is Context, id is Id, definition is map)
    precondition
    {
        annotation { "Name" : "Ukupna duljina (X)" }
        isLength(definition.frameLength, FRAME_LENGTH_BOUNDS);

        annotation { "Name" : "Vanjska širina (Y)" }
        isLength(definition.frameWidth, FRAME_WIDTH_BOUNDS);

        annotation { "Name" : "Ukupna visina (Z)" }
        isLength(definition.frameHeight, FRAME_HEIGHT_BOUNDS);

        annotation { "Name" : "Prednja osovina (X)" }
        isLength(definition.frontAxleX, AXLE_X_FRONT_BOUNDS);

        annotation { "Name" : "Stražnja osovina (X)" }
        isLength(definition.rearAxleX, AXLE_X_REAR_BOUNDS);

        annotation { "Name" : "Širina profila grede (Y)" }
        isLength(definition.railWidth, RAIL_WIDTH_BOUNDS);

        annotation { "Name" : "Debljina stijenke" }
        isLength(definition.wallThick, WALL_THICK_BOUNDS);

        annotation { "Name" : "Zazor za spojeve" }
        isLength(definition.clearance, CLEARANCE_BOUNDS);

        annotation { "Name" : "Dodaj radijuse (Fillet)", "Default" : true }
        definition.addFillets is boolean;

        if (definition.addFillets)
        {
            annotation { "Name" : "Radijus ruba (Fillet)" }
            isLength(definition.filletRadius, FILLET_RADIUS_BOUNDS);
        }

        annotation { "Name" : "Prikaži referentnu ravninu tla (Z=-33)", "Default" : false }
        definition.showGroundRef is boolean;
    }
    {
        const L = definition.frameLength;      // 290.0 mm
        const W = definition.frameWidth;       // 68.0 mm
        const H = definition.frameHeight;      // 26.5 mm
        const halfW = W / 2;                   // 34.0 mm
        const rw = definition.railWidth;       // 5.2 mm
        const wt = definition.wallThick;       // 1.8 mm
        const fx = definition.frontAxleX;      // 19.0 mm
        const rx = definition.rearAxleX;       // 246.0 mm
        const cl = definition.clearance;       // 0.25 mm

        // Ključne Z koordinate (ishodište na prednjem vrhu šasije Z = 0)
        const zTopFront   = 0.0 * millimeter;
        const zTopMid     = -11.5 * millimeter; // spušteni srednji dio (authentic Deuce sweep)
        const zBotMid     = -H;                 // -26.5 mm
        const railHFront  = 11.5 * millimeter;
        const railHRear   = 11.0 * millimeter;

        // --------------------------------------------------------------------
        // 1. LIJEVA I DESNA GLAVNA GREDA (BOČNI PROFIL U XZ RAVNINI)
        //    normal = (0, -1, 0), xAxis = (1, 0, 0) => local Y = normal x xAxis = (0, 0, +1)
        // --------------------------------------------------------------------
        const sidePlaneRight = plane(
            vector(0 * millimeter, halfW, 0 * millimeter),
            vector(0, -1, 0),
            vector(1, 0, 0)
        );

        const railSketch = newSketchOnPlane(context, id + "railProfileSketch", {
            "sketchPlane" : sidePlaneRight
        });

        // Gornja kontura grede (sprijeda X=0 prema straga X=290)
        const pTop0 = vector(0 * millimeter, zTopFront);
        const pTop1 = vector(36 * millimeter, zTopFront);
        const pTop2 = vector(72 * millimeter, zTopMid);
        const pTop3 = vector(210 * millimeter, zTopMid);
        const pTop4 = vector(230 * millimeter, -2.5 * millimeter);
        const pTop5 = vector(262 * millimeter, -2.5 * millimeter);
        const pTop6 = vector(L, -6.5 * millimeter);

        // Donja kontura grede (straga prema naprijed)
        const pBot6 = vector(L, -6.5 * millimeter - railHRear);
        const pBot5 = vector(262 * millimeter, -2.5 * millimeter - railHRear);
        const pBot4 = vector(230 * millimeter, -2.5 * millimeter - railHRear);
        const pBot3 = vector(212 * millimeter, zBotMid);
        const pBot2 = vector(70 * millimeter, zBotMid);
        const pBot1 = vector(38 * millimeter, zTopFront - railHFront);
        const pBot0 = vector(0 * millimeter, zTopFront - railHFront);

        const topPts = [pTop0, pTop1, pTop2, pTop3, pTop4, pTop5, pTop6];
        const botPts = [pBot6, pBot5, pBot4, pBot3, pBot2, pBot1, pBot0];
        const allPts = concatenateArrays([topPts, botPts]);

        for (var i = 0; i < size(allPts); i += 1)
        {
            const a = allPts[i];
            const b = allPts[(i + 1) % size(allPts)];
            skLineSegment(railSketch, "edge_" ~ i, {
                "start" : a,
                "end"   : b
            });
        }

        // Otvori za olakšanje (lightening holes) u srednjem dijelu grede
        const holeXs = [100, 128, 156, 184];
        for (var hIdx = 0; hIdx < size(holeXs); hIdx += 1)
        {
            skCircle(railSketch, "hole_" ~ hIdx, {
                "center" : vector(holeXs[hIdx] * millimeter, -19.0 * millimeter),
                "radius" : 3.2 * millimeter
            });
        }

        skSolve(railSketch);

        // Ekstruzija desne grede prema unutra (-Y) za rw
        opExtrude(context, id + "railRight", {
            "entities" : qSketchRegion(id + "railProfileSketch", true),
            "direction" : vector(0, -1, 0),
            "endBound" : BoundingType.BLIND,
            "endDepth" : rw
        });

        // Zrcaljenje za lijevu gredu preko XZ ravnine (Y = 0)
        const mirrorPlaneXZ = plane(
            vector(0 * millimeter, 0 * millimeter, 0 * millimeter),
            vector(0, 1, 0),
            vector(1, 0, 0)
        );
        opPattern(context, id + "railLeft", {
            "entities" : qCreatedBy(id + "railRight", EntityType.BODY),
            "transforms" : [mirrorAcross(mirrorPlaneXZ)],
            "instanceNames" : ["left"]
        });

        // --------------------------------------------------------------------
        // 2. KRIŽNI NOSAČI (CROSSMEMBERS) + PREDNJA / STRAŽNJA OSOVINA
        // --------------------------------------------------------------------
        const innerHalfY = halfW - rw; // 28.8 mm

        // 2a. Prednji nosač (Front Crossmember — kod X = fx = 19.0 mm)
        fCuboid(context, id + "crossFront", {
            "corner1" : vector(fx - 4.5 * millimeter, -innerHalfY - 0.5 * millimeter, zTopFront - 9.5 * millimeter),
            "corner2" : vector(fx + 4.5 * millimeter,  innerHalfY + 0.5 * millimeter, zTopFront - 1.5 * millimeter)
        });

        // Rupa za centralni svornjak lisnate opruge na prednjem nosaču
        const frontPinPlane = plane(
            vector(fx, 0 * millimeter, zTopFront - 1.5 * millimeter),
            vector(0, 0, 1),
            vector(1, 0, 0)
        );
        const frontPinHole = newSketchOnPlane(context, id + "frontPinSketch", {
            "sketchPlane" : frontPinPlane
        });
        skCircle(frontPinHole, "pin", {
            "center" : vector(0 * millimeter, 0 * millimeter),
            "radius" : 1.8 * millimeter + cl
        });
        skSolve(frontPinHole);
        opExtrude(context, id + "frontPinCut", {
            "entities" : qSketchRegion(id + "frontPinSketch"),
            "direction" : vector(0, 0, -1),
            "endBound" : BoundingType.BLIND,
            "endDepth" : 10 * millimeter
        });
        opBoolean(context, id + "frontPinBool", {
            "tools" : qCreatedBy(id + "frontPinCut", EntityType.BODY),
            "targets" : qCreatedBy(id + "crossFront", EntityType.BODY),
            "operationType" : BooleanOperationType.SUBTRACTION
        });

        // 2b. Prednji nosač maske / hladnjaka (kod X = 0.5..6.0 mm)
        fCuboid(context, id + "crossNose", {
            "corner1" : vector(0.5 * millimeter, -innerHalfY - 0.5 * millimeter, zTopFront - 8.5 * millimeter),
            "corner2" : vector(6.0 * millimeter,  innerHalfY + 0.5 * millimeter, zTopFront - 1.5 * millimeter)
        });

        // 2c. Srednji K-member nosač (X = 128..146 mm) s tunelom za kardan
        fCuboid(context, id + "crossCenter", {
            "corner1" : vector(128 * millimeter, -innerHalfY - 0.5 * millimeter, zBotMid + wt),
            "corner2" : vector(146 * millimeter,  innerHalfY + 0.5 * millimeter, zTopMid - 1.5 * millimeter)
        });

        // normal = (1, 0, 0), xAxis = (0, 1, 0) => local Y = normal x xAxis = (0, 0, +1)
        const tunnelPlane = plane(
            vector(127 * millimeter, 0 * millimeter, zTopMid),
            vector(1, 0, 0),
            vector(0, 1, 0)
        );
        const tunnelSketch = newSketchOnPlane(context, id + "tunnelSketch", {
            "sketchPlane" : tunnelPlane
        });
        skCircle(tunnelSketch, "tunnel", {
            "center" : vector(0 * millimeter, -6.5 * millimeter),
            "radius" : 5.5 * millimeter + cl
        });
        skSolve(tunnelSketch);
        opExtrude(context, id + "tunnelCut", {
            "entities" : qSketchRegion(id + "tunnelSketch"),
            "direction" : vector(1, 0, 0),
            "endBound" : BoundingType.BLIND,
            "endDepth" : 22 * millimeter
        });
        opBoolean(context, id + "tunnelBool", {
            "tools" : qCreatedBy(id + "tunnelCut", EntityType.BODY),
            "targets" : qCreatedBy(id + "crossCenter", EntityType.BODY),
            "operationType" : BooleanOperationType.SUBTRACTION
        });

        // 2d. Stražnji nosač iznad osovine (Rear Crossmember — X = rx = 246.0 mm)
        fCuboid(context, id + "crossRearAxle", {
            "corner1" : vector(rx - 5.0 * millimeter, -innerHalfY - 0.5 * millimeter, -11.5 * millimeter),
            "corner2" : vector(rx + 5.0 * millimeter,  innerHalfY + 0.5 * millimeter, -3.5 * millimeter)
        });

        // 2e. Završni stražnji nosač (X = L-7 .. L-1 mm)
        fCuboid(context, id + "crossRearEnd", {
            "corner1" : vector(L - 7.0 * millimeter, -innerHalfY - 0.5 * millimeter, -16.0 * millimeter),
            "corner2" : vector(L - 1.0 * millimeter,  innerHalfY + 0.5 * millimeter, -8.0 * millimeter)
        });

        // --------------------------------------------------------------------
        // 3. SPAJANJE U JEDNO TIJELO + FILLETI
        // --------------------------------------------------------------------
        const allParts = qUnion([
            qCreatedBy(id + "railRight", EntityType.BODY),
            qCreatedBy(id + "railLeft", EntityType.BODY),
            qCreatedBy(id + "crossNose", EntityType.BODY),
            qCreatedBy(id + "crossFront", EntityType.BODY),
            qCreatedBy(id + "crossCenter", EntityType.BODY),
            qCreatedBy(id + "crossRearAxle", EntityType.BODY),
            qCreatedBy(id + "crossRearEnd", EntityType.BODY)
        ]);

        opBoolean(context, id + "mergeChassis", {
            "tools" : allParts,
            "operationType" : BooleanOperationType.UNION
        });

        if (definition.addFillets)
        {
            const chassisBody = qCreatedBy(id + "railRight", EntityType.BODY);
            const allEdges = qOwnedByBody(chassisBody, EntityType.EDGE);
            const r = definition.filletRadius;
            try silent
            {
                opFillet(context, id + "frameFillet", {
                    "entities" : allEdges,
                    "radius" : r
                });
            }
            catch (e)
            {
                // Ako neki mali spoj ne dopušta zadani radijus, pokušaj s manjim sigurnim radijusom
                try silent
                {
                    opFillet(context, id + "frameFilletFallback", {
                        "entities" : allEdges,
                        "radius" : 0.4 * millimeter
                    });
                }
            }
        }

        // Opciona tanka referentna ploča tla (Z = -33.0 mm) za brzu vizualnu provjeru
        if (definition.showGroundRef)
        {
            fCuboid(context, id + "groundRef", {
                "corner1" : vector(-15 * millimeter, -55 * millimeter, -33.5 * millimeter),
                "corner2" : vector(L + 15 * millimeter, 55 * millimeter, -33.0 * millimeter)
            });
        }

        // Spremanje ključnih dimenzija u Context varijable za sljedeće module (02..09)
        setVariable(context, "SCALE_WB", rx - fx);
        setVariable(context, "FRONT_AXLE_X", fx);
        setVariable(context, "REAR_AXLE_X", rx);
        setVariable(context, "GROUND_Z", -33.0 * millimeter);
        setVariable(context, "CHASSIS_WIDTH", W);
        setVariable(context, "PRINT_CLEARANCE", cl);
    });
