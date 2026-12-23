import type * as THREE from 'three'
import { VRMExpressionMorphTargetBind, type VRM } from '@pixiv/three-vrm'

/**
 * VRoid Studio's happy face is a laugh, with closed eyes and an open mouth, and its surprised
 * face opens the mouth too. An answer keeps its emotion while the teacher speaks, so with the
 * lip sync on top the avatar seemed to shout. These faces use the same model's separate shapes,
 * which keep the eyes open and leave the mouth to the speech.
 */
const SPEAKING_FACES = {
  happy: { whole: 'Fcl_ALL_Joy', parts: ['Fcl_BRW_Fun', 'Fcl_MTH_Fun'] },
  surprised: { whole: 'Fcl_ALL_Surprised', parts: ['Fcl_BRW_Surprised', 'Fcl_EYE_Surprised'] }
}

/** Changes only the expressions that still use VRoid's whole face. Other models stay as they are. */
export function softenVroidFaces(vrm: VRM): void {
  for (const [name, { whole, parts }] of Object.entries(SPEAKING_FACES)) {
    const expression = vrm.expressionManager?.getExpression(name)
    for (const bind of [...(expression?.binds ?? [])]) {
      if (!(bind instanceof VRMExpressionMorphTargetBind)) continue
      const shapes = shapeIndexes(bind.primitives)
      const indexes = parts.map((part) => shapes[part])
      if (shapes[whole] !== bind.index || indexes.includes(undefined)) continue
      expression?.deleteBind(bind)
      for (const index of indexes as number[]) {
        const { primitives, weight } = bind
        expression?.addBind(new VRMExpressionMorphTargetBind({ primitives, index, weight }))
      }
    }
  }
}

function shapeIndexes(primitives: THREE.Mesh[]): Record<string, number | undefined> {
  return primitives[0]?.morphTargetDictionary ?? {}
}
