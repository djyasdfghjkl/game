import { Color, Material, Mesh, primitives, utils } from 'cc';

/**
 * Centralized cache for procedural Meshes and Materials so units, buildings,
 * projectiles, and VFX share GPU buffers and maximize batching / instancing.
 */
export class SharedRenderResources {
    private static matCache: Record<string, Material> = {};
    private static meshCache: Record<string, Mesh> = {};

    static getUnlitMaterial(color: Color, transparent = false, instanced = false): Material {
        const useInstancing = instanced && !transparent;
        const key = `${color.r}_${color.g}_${color.b}_${color.a}_${transparent ? 1 : 0}_${useInstancing ? 1 : 0}`;
        let mat = this.matCache[key];
        if (!mat || !mat.isValid) {
            mat = new Material();
            if (transparent) {
                mat.initialize({
                    effectName: 'builtin-unlit',
                    states: {
                        blendState: { targets: [{ blend: true }] },
                        depthStencilState: { depthWrite: false },
                    },
                });
            } else {
                mat.initialize({
                    effectName: 'builtin-unlit',
                    defines: useInstancing ? { USE_INSTANCING: true } : undefined,
                });
            }
            mat.setProperty('mainColor', color);
            this.matCache[key] = mat;
        }
        return mat;
    }

    static getBoxMesh(w: number, h: number, l: number): Mesh {
        const key = `box_${w.toFixed(3)}_${h.toFixed(3)}_${l.toFixed(3)}`;
        let mesh = this.meshCache[key];
        if (!mesh || !mesh.isValid) {
            mesh = utils.MeshUtils.createMesh(primitives.box({ width: w, height: h, length: l }));
            this.meshCache[key] = mesh;
        }
        return mesh;
    }

    static getSphereMesh(radius: number, segments = 8): Mesh {
        const key = `sphere_${radius.toFixed(3)}_${segments}`;
        let mesh = this.meshCache[key];
        if (!mesh || !mesh.isValid) {
            mesh = utils.MeshUtils.createMesh(primitives.sphere(radius, { segments }));
            this.meshCache[key] = mesh;
        }
        return mesh;
    }

    static getTorusMesh(outerR: number, tubeR: number, radialSeg = 6, tubularSeg = 16): Mesh {
        const key = `torus_${outerR.toFixed(3)}_${tubeR.toFixed(3)}_${radialSeg}_${tubularSeg}`;
        let mesh = this.meshCache[key];
        if (!mesh || !mesh.isValid) {
            mesh = utils.MeshUtils.createMesh(
                primitives.torus(outerR, tubeR, { radialSegments: radialSeg, tubularSegments: tubularSeg }),
            );
            this.meshCache[key] = mesh;
        }
        return mesh;
    }

    static getCylinderMesh(r: number, h: number, radialSeg = 12): Mesh {
        const key = `cyl_${r.toFixed(3)}_${h.toFixed(3)}_${radialSeg}`;
        let mesh = this.meshCache[key];
        if (!mesh || !mesh.isValid) {
            mesh = utils.MeshUtils.createMesh(primitives.cylinder(r, r, h, { radialSegments: radialSeg }));
            this.meshCache[key] = mesh;
        }
        return mesh;
    }

    static getConeMesh(r: number, h: number, radialSeg = 7): Mesh {
        const key = `cone_${r.toFixed(3)}_${h.toFixed(3)}_${radialSeg}`;
        let mesh = this.meshCache[key];
        if (!mesh || !mesh.isValid) {
            mesh = utils.MeshUtils.createMesh(primitives.cone(r, h, { radialSegments: radialSeg }));
            this.meshCache[key] = mesh;
        }
        return mesh;
    }
}
