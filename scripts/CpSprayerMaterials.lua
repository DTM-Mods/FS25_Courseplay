--- CourseCorrect (ORCH-058): the thick mist of mist-cannon sprayers (the Beans & Alpacas Pack's Kuhn AFS 600) is
--- drawn by plates (ShaderPlaneEffect) fixed to liquid fertilizer (defaultFillType, dynamicFillType false) with the
--- materials sprayerCannonSolid and sprayerCannonBillboard of the game's sprayer material holder
--- (data/effects/sprayer/sprayerMeshes_materialHolder.i3d). A plate looks its material up ONCE, when the vehicle loads
--- (the spray report showed hasValidMaterial=false). A map loads that holder through its own effects list (map xml
--- <additionalFiles>, the game's maps use $data/effects/effects.xml); a map that brings its own copy without those two
--- (NF Marsch: its copy adds liquid lime and drops them) leaves the plates without a material: MaterialManager:getMaterial
--- returns nil, no fallback, only the thin particles show.
--- CourseCorrect checks for those materials when the game loads the mods' material holders (after the map's, before
--- any vehicle) and, when one is missing, loads the game's own holder; every material the map or a mod had set before
--- is put back, so only the missing ones are added. cc.21 did this at the first update, after the vehicles had loaded:
--- too late for the plates.
CpSprayerMaterials = {}
CpSprayerMaterials.FILENAME = "data/effects/sprayer/sprayerMeshes_materialHolder.i3d"
--- fill type, material type of the game's holder that a map may leave out
CpSprayerMaterials.NEEDED = {
    {"LIQUIDFERTILIZER", "sprayerCannonSolid"},
    {"LIQUIDFERTILIZER", "sprayerCannonBillboard"},
}

--- The needed materials the game doesn't have, as "FILLTYPE/materialType" names.
function CpSprayerMaterials.getMissing()
    local missing = {}
    for _, needed in ipairs(CpSprayerMaterials.NEEDED) do
        local fillType = g_fillTypeManager:getFillTypeIndexByName(needed[1])
        if fillType ~= nil and g_materialManager:getMaterialTypeByName(needed[2]) ~= nil
                and g_materialManager:getMaterial(fillType, needed[2], 1) == nil then
            table.insert(missing, needed[1] .. "/" .. needed[2])
        end
    end
    return missing
end

--- Copy of every material known now: {fillType, materialType, materialIndex, materialId}.
function CpSprayerMaterials.getKnownMaterials()
    local known = {}
    for fillType, materialTypes in pairs(g_materialManager.materials or {}) do
        for materialType, materials in pairs(materialTypes) do
            for materialIndex, materialId in pairs(materials) do
                table.insert(known, {fillType, materialType, materialIndex, materialId})
            end
        end
    end
    return known
end

function CpSprayerMaterials:loadMap()
    self.checked = false
end

function CpSprayerMaterials:deleteMap()
    self.checked = false
end

--- Loads the game's holder when the needed materials are missing; once per map load.
function CpSprayerMaterials:loadMissing()
    if self.checked then
        return
    end
    self.checked = true
    if g_dedicatedServerInfo ~= nil or g_materialManager == nil or g_fillTypeManager == nil then
        return
    end
    local missing = CpSprayerMaterials.getMissing()
    if #missing == 0 then
        return
    end
    CpUtil.info("Sprayer mist: this map has no %s material, loading the game's own (%s)",
            table.concat(missing, ", "), CpSprayerMaterials.FILENAME)
    self.knownMaterials = CpSprayerMaterials.getKnownMaterials()
    g_i3DManager:loadI3DFileAsync(CpSprayerMaterials.FILENAME, true, true, CpSprayerMaterials.onHolderLoaded, self, nil)
end

--- The game loads the mods' material holders after the map's and before the vehicles: the right moment.
function CpSprayerMaterials.beforeModMaterialHolders()
    CpSprayerMaterials:loadMissing()
end

--- Fallback, should the game not call loadModMaterialHolders: at the first update (too late for vehicles already loaded).
function CpSprayerMaterials:update(dt)
    self:loadMissing()
end

function CpSprayerMaterials:onHolderLoaded(i3dNode, failedReason, args)
    -- the material holder's nodes call MaterialUtil.onCreateMaterial while loading; keep them like the game keeps the
    -- holders of mods (their materials live on these nodes)
    g_materialManager:materialHolderLoaded(i3dNode, failedReason, args)
    -- put back what the map and the mods had set, so only the missing materials are new
    for _, known in ipairs(self.knownMaterials or {}) do
        g_materialManager.materials[known[1]][known[2]][known[3]] = known[4]
    end
    self.knownMaterials = nil
    local stillMissing = CpSprayerMaterials.getMissing()
    if #stillMissing == 0 then
        CpUtil.info("Sprayer mist: materials loaded")
    else
        CpUtil.info("Sprayer mist: still missing %s", table.concat(stillMissing, ", "))
    end
end

if MaterialManager ~= nil and MaterialManager.loadModMaterialHolders ~= nil then
    MaterialManager.loadModMaterialHolders = Utils.prependedFunction(MaterialManager.loadModMaterialHolders,
            CpSprayerMaterials.beforeModMaterialHolders)
end
addModEventListener(CpSprayerMaterials)
