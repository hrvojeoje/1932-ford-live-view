FeatureScript 2549;
import(path : "onshape/std/common.fs", version : "2549.0");

/*
 * ============================================================================
 *  1932 Ford 3-Window Coupe Hot Rod (Mad Max) — Mjerilo 1:14
 *  Modul: 06_Prednja_Maska_i_Farovi (Grille Shell + Bars + Bullet Headlights)
 *  Dokument: 1932_Ford_Coupe_1_14 (9c547b01feb4d54afb4d62b6)
 *  Workspace: 2e3ae6381f617e1023ac4d2a
 *
 *  ZAKLJUČANI KOORDINATNI SUSTAV (1:14):
 *    - Prednji nosač šasije (crossNose): X = 0.5..6.0 mm, Z = -8.5..-1.5 mm
 *    - Prednja maska (Deuce shell): X = 0.0..11.0 mm, Y = -22.0..+22.0 mm, Z = -1.5..+44.0 mm
 *    - Farovi (L/R bullet buckets): Y = ±35.0 mm, X = 7.0 mm, Z = +10.0 mm
 *    - Minimalna debljina stijenke >= 1.2 mm (ovdje 1.6 - 2.2 mm), zazor 0.25 mm
 * ============================================================================
 */

const GRILLE_X_BOUNDS = { (millimeter) : [-10, 0.5, 40] } as LengthBoundSpec;
const GRILLE_WIDTH_BOUNDS = { (millimeter) : [24, 44, 80] } as LengthBoundSpec;
const GRILLE_HEIGHT_BOUNDS = { (millimeter) : [25, 45.5, 75] } as LengthBoundSpec;
const GRILLE_DEPTH_BOUNDS = { (millimeter) : [5, 10.5, 25] } as LengthBoundSpec;
const SHELL_WALL_BOUNDS = { (millimeter) : [1.2, 2.2, 5.0] } as LengthBoundSpec;
const HEADLIGHT_Y_BOUNDS = { (millimeter) : [20, 35.0, 55] } as LengthBoundSpec;
const HEADLIGHT_Z_BOUNDS = { (millimeter) : [-5, 10.0, 35] } as LengthBoundSpec;
const HEADLIGHT_RAD_BOUNDS = { (millimeter) : [4.0, 8.2, 16.0] } as LengthBoundSpec;
const CLEARANCE_BOUNDS = { (millimeter) : [0.0, 0.25, 2.0] } as LengthBoundSpec;
const FILLET_RAD_BOUNDS = { (millimeter) : [0.1, 0.8, 3.0] } as LengthBoundSpec;

annotation { "Feature Type Name" : "06_Prednja_Maska_i_Farovi (1932 Ford 1:14)",
             "Feature Type Description" : "Deuce prednja maska hladnjaka s letvicama i par okruglih bullet farova na poprečnoj šipci." }
export const buildGrilleAndLights1932 = defineFeature(function(context is Context, id is Id, definition is map)
    precondition
    {
        annotation { "Name" : "Početni X maske" }
        isLength(definition.grilleX, GRILLE_X_BOUNDS);

        annotation { "Name" : "Vanjska širina maske (Y)" }
        isLength(definition.grilleWidth, GRILLE_WIDTH_BOUNDS);

        annotation { "Name" : "Visina maske (Z)" }
        isLength(definition.grilleHeight, GRILLE_HEIGHT_BOUNDS);

        annotation { "Name" : "Dubina maske (X)" }
        isLength(definition.grilleDepth, GRILLE_DEPTH_BOUNDS);

        annotation { "Name" : "Debljina ljuske maske" }
        isLength(definition.wallThick, SHELL_WALL_BOUNDS);

        annotation { "Name" : "Pozicija farova ±Y" }
        isLength(definition.headlightY, HEADLIGHT_Y_BOUNDS);

        annotation { "Name" : "Visina centra farova Z" }
        isLength(definition.headlightZ, HEADLIGHT_Z_BOUNDS);

        annotation { "Name" : "Radijus fara" }
        isLength(definition.headlightRadius, HEADLIGHT_RAD_BOUNDS);

        annotation { "Name" : "Zazor za spojeve" }
        isLength(definition.clearance, CLEARANCE_BOUNDS);

        annotation { "Name" : "Uključi farove i nosač", "Default" : true }
        definition.includeHeadlights is boolean;

        annotation { "Name" : "Dodaj radijuse (Fillet)", "Default" : true }
        definition.addFillets is boolean;

        if (definition.addFillets)
        {
            annotation { "Name" : "Radijus ruba (Fillet)" }
            isLength(definition.filletRadius, FILLET_RAD_BOUNDS);
        }
    }
    {
        const x0 = definition.grilleX;
        const W = definition.grilleWidth;
        const halfW = W / 2;
        const H = definition.grilleHeight;
        const D = definition.grilleDepth;
        const wt = definition.wallThick;
        const zBase = -1.5 * millimeter; // sjeda na gornju ravninu crossNose u 01_Sasija
        const zTop = zBase + H;

        // 1. VANJSKI OKVIR DEUCE MASKE (YZ ravnina, normal=+X, xAxis=+Y => local Y = +Z)
        const frontPlane = plane(
            vector(x0, 0 * millimeter, 0 * millimeter),
            vector(1, 0, 0),
            vector(0, 1, 0)
        );
        const outerSk = newSketchOnPlane(context, id + "grilleOuterSketch", {
            "sketchPlane" : frontPlane
        });

        const outerPts = [
            vector(-halfW * 0.90, zBase),
            vector( halfW * 0.90, zBase),
            vector( halfW,        zBase + H * 0.62),
            vector( halfW * 0.80, zTop - 3.5 * millimeter),
            vector( halfW * 0.35, zTop),
            vector(-halfW * 0.35, zTop),
            vector(-halfW * 0.80, zTop - 3.5 * millimeter),
            vector(-halfW,        zBase + H * 0.62)
        ];
        for (var i = 0; i < size(outerPts); i += 1)
        {
            skLineSegment(outerSk, "o_" ~ i, {
                "start" : outerPts[i],
                "end"   : outerPts[(i + 1) % size(outerPts)]
            });
        }
        skSolve(outerSk);

        opExtrude(context, id + "grilleShell", {
            "entities" : qSketchRegion(id + "grilleOuterSketch"),
            "direction" : vector(1, 0, 0),
            "endBound" : BoundingType.BLIND,
            "endDepth" : D
        });

        // 2. UNUTARNJI OTVOR ZA REŠETKU (ostavlja rub debljine wt)
        const innerSk = newSketchOnPlane(context, id + "grilleInnerSketch", {
            "sketchPlane" : plane(vector(x0 - 0.5 * millimeter, 0 * millimeter, 0 * millimeter), vector(1, 0, 0), vector(0, 1, 0))
        });
        const inW = halfW - wt;
        const inPts = [
            vector(-inW * 0.88, zBase + wt),
            vector( inW * 0.88, zBase + wt),
            vector( inW,        zBase + H * 0.62),
            vector( inW * 0.78, zTop - 3.5 * millimeter - wt * 0.5),
            vector( inW * 0.32, zTop - wt),
            vector(-inW * 0.32, zTop - wt),
            vector(-inW * 0.78, zTop - 3.5 * millimeter - wt * 0.5),
            vector(-inW,        zBase + H * 0.62)
        ];
        for (var j = 0; j < size(inPts); j += 1)
        {
            skLineSegment(innerSk, "i_" ~ j, {
                "start" : inPts[j],
                "end"   : inPts[(j + 1) % size(inPts)]
            });
        }
        skSolve(innerSk);
        opExtrude(context, id + "grilleCut", {
            "entities" : qSketchRegion(id + "grilleInnerSketch"),
            "direction" : vector(1, 0, 0),
            "endBound" : BoundingType.BLIND,
            "endDepth" : D + 1.0 * millimeter
        });
        opBoolean(context, id + "grilleHollow", {
            "tools" : qCreatedBy(id + "grilleCut", EntityType.BODY),
            "targets" : qCreatedBy(id + "grilleShell", EntityType.BODY),
            "operationType" : BooleanOperationType.SUBTRACTION
        });

        // 3. VERTIKALNE LETVICE REŠETKE (1.2 mm širine, printabilno na 0.4 mm mlaznici)
        const slatToolList = [];
        for (var s = -5; s <= 5; s += 1)
        {
            const yPos = s * 3.1 * millimeter;
            const slatId = id + ("slat_" ~ (s + 5));
            fCuboid(context, slatId, {
                "corner1" : vector(x0 + 1.6 * millimeter, yPos - 0.6 * millimeter, zBase + wt - 0.3 * millimeter),
                "corner2" : vector(x0 + 3.4 * millimeter, yPos + 0.6 * millimeter, zTop - wt + 0.3 * millimeter)
            });
            slatToolList = append(slatToolList, qCreatedBy(slatId, EntityType.BODY));
        }
        // Centralna stražnja ploča hladnjaka (daje čvrstoću i nepropusnost za 3D print)
        fCuboid(context, id + "radCore", {
            "corner1" : vector(x0 + D - 2.0 * millimeter, -inW * 0.9, zBase + wt),
            "corner2" : vector(x0 + D,                     inW * 0.9, zTop - wt)
        });
        slatToolList = append(slatToolList, qCreatedBy(id + "radCore", EntityType.BODY));
        slatToolList = append(slatToolList, qCreatedBy(id + "grilleShell", EntityType.BODY));
        opBoolean(context, id + "mergeGrille", {
            "tools" : qUnion(slatToolList),
            "operationType" : BooleanOperationType.UNION
        });

        // 4. FAROVI (BULLET HEADLIGHTS) + POPREČNA ŠIPKA
        if (definition.includeHeadlights)
        {
            const hy = definition.headlightY;
            const hz = definition.headlightZ;
            const hr = definition.headlightRadius;
            const hlX = x0 + 5.5 * millimeter;

            // Poprečna šipka nosača farova
            fCylinder(context, id + "lightBar", {
                "bottomCenter" : vector(hlX, -hy, hz - hr - 1.8 * millimeter),
                "topCenter"    : vector(hlX,  hy, hz - hr - 1.8 * millimeter),
                "radius"       : 1.5 * millimeter
            });

            for (var side in [-1, 1])
            {
                const tag = side > 0 ? "R" : "L";
                const yPos = side * hy;

                // Stalak od šipke do fara
                fCylinder(context, id + ("hlPost_" ~ tag), {
                    "bottomCenter" : vector(hlX, yPos, hz - hr - 1.8 * millimeter),
                    "topCenter"    : vector(hlX, yPos, hz - hr * 0.4),
                    "radius"       : 1.6 * millimeter
                });

                // Tijelo fara (konusni bullet)
                fCone(context, id + ("hlBody_" ~ tag), {
                    "bottomCenter" : vector(hlX - 4.0 * millimeter, yPos, hz),
                    "topCenter"    : vector(hlX + 9.0 * millimeter, yPos, hz),
                    "bottomRadius" : hr,
                    "topRadius"    : hr * 0.38
                });

                // Udubljenje za leću fara
                fCylinder(context, id + ("hlLensCut_" ~ tag), {
                    "bottomCenter" : vector(hlX - 4.4 * millimeter, yPos, hz),
                    "topCenter"    : vector(hlX - 2.6 * millimeter, yPos, hz),
                    "radius"       : hr - 1.2 * millimeter
                });
                opBoolean(context, id + ("hlSub_" ~ tag), {
                    "tools" : qCreatedBy(id + ("hlLensCut_" ~ tag), EntityType.BODY),
                    "targets" : qCreatedBy(id + ("hlBody_" ~ tag), EntityType.BODY),
                    "operationType" : BooleanOperationType.SUBTRACTION
                });
            }

            opBoolean(context, id + "mergeLights", {
                "tools" : qUnion([
                    qCreatedBy(id + "lightBar", EntityType.BODY),
                    qCreatedBy(id + "hlPost_L", EntityType.BODY),
                    qCreatedBy(id + "hlPost_R", EntityType.BODY),
                    qCreatedBy(id + "hlBody_L", EntityType.BODY),
                    qCreatedBy(id + "hlBody_R", EntityType.BODY)
                ]),
                "operationType" : BooleanOperationType.UNION
            });
        }

        // 5. FILLETI NA MASCI
        if (definition.addFillets)
        {
            const edges = qOwnedByBody(qCreatedBy(id + "grilleShell", EntityType.BODY), EntityType.EDGE);
            try silent
            {
                opFillet(context, id + "grilleFillet", {
                    "entities" : edges,
                    "radius" : definition.filletRadius
                });
            }
            catch (e)
            {
                try silent
                {
                    opFillet(context, id + "grilleFilletFallback", {
                        "entities" : edges,
                        "radius" : 0.4 * millimeter
                    });
                }
            }
        }
    });
