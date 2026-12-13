import { del, put } from "@vercel/blob";
import { existsSync } from "node:fs";
import { readdir, readFile, writeFile } from "node:fs/promises";
import path from "node:path";

const UUID_RE = /^[a-f0-9]{8}(?:-[a-f0-9]{4}){3}-[a-f0-9]{12}$/;
const MULTIPART_THRESHOLD = 5 * 1024 * 1024;
const CATALOG_PATH = path.join(process.cwd(), "data", "catalog.json");
const ASSET_LIBRARY_DIR = process.env.ASSET_LIBRARY_DIR || path.join(process.cwd(), ".asset-library");

const args = new Set(process.argv.slice(2));
const dryRun = args.has("--dry-run");
const prune = args.has("--prune");

function assetSlug(name) {
  return name.toLowerCase().replace(/[^a-z0-9]+/g, "-").replace(/^-|-$/g, "") || "3d-asset";
}

function normalizeFileEntry(value) {
  if (typeof value === "string") return value || undefined;
  if (value && typeof value === "object" && typeof value.filename === "string") {
    return value.filename || undefined;
  }
  return undefined;
}

function normalizeAsset(raw) {
  const files = raw.files ?? {};
  const normalized = {
    model: normalizeFileEntry(files.model) ?? "model.glb",
  };
  const blend = normalizeFileEntry(files.blend);
  const extras = normalizeFileEntry(files.extras);
  const cover = normalizeFileEntry(files.cover);
  if (blend) normalized.blend = blend;
  if (extras) normalized.extras = extras;
  if (cover) normalized.cover = cover;
  return {
    ...raw,
    files: normalized,
  };
}

function detectCoverType(data) {
  if (data.subarray(0, 8).equals(Buffer.from([137, 80, 78, 71, 13, 10, 26, 10]))) {
    return { contentType: "image/png", ext: "png" };
  }
  if (data[0] === 255 && data[1] === 216 && data[2] === 255) {
    return { contentType: "image/jpeg", ext: "jpg" };
  }
  if (data.toString("ascii", 0, 4) === "RIFF" && data.toString("ascii", 8, 12) === "WEBP") {
    return { contentType: "image/webp", ext: "webp" };
  }
  throw new Error("Unsupported cover image format (expected PNG, JPEG, or WebP).");
}

async function loadEnvFiles() {
  for (const filename of [".env.local", ".env"]) {
    const filePath = path.join(process.cwd(), filename);
    if (!existsSync(filePath)) continue;
    const raw = await readFile(filePath, "utf8");
    for (const line of raw.split(/\r?\n/)) {
      const trimmed = line.trim();
      if (!trimmed || trimmed.startsWith("#")) continue;
      const eq = trimmed.indexOf("=");
      if (eq <= 0) continue;
      const key = trimmed.slice(0, eq).trim();
      let value = trimmed.slice(eq + 1).trim();
      if (
        (value.startsWith('"') && value.endsWith('"') && value.length >= 2) ||
        (value.startsWith("'") && value.endsWith("'") && value.length >= 2)
      ) {
        value = value.slice(1, -1);
      }
      if (process.env[key] === undefined) {
        process.env[key] = value;
      }
    }
  }
}

function hasCompleteUrls(existing, asset, hasCover) {
  if (!existing || existing.revision !== asset.revision || !existing.urls) return false;
  if (!existing.urls.model || !existing.urls.install) return false;
  if (hasCover && !existing.urls.cover) return false;
  if (!hasCover && existing.urls.cover) return false;
  if (asset.outfits?.length) {
    if (!existing.urls.outfits) return false;
    for (const outfit of asset.outfits) {
      const entry = existing.urls.outfits[outfit.id];
      if (!entry?.model || !entry?.install) return false;
    }
  }
  return true;
}

function collectBlobUrls(catalog) {
  const urls = new Set();
  const addUrl = (raw) => {
    if (typeof raw !== "string" || !raw) return;
    try {
      const parsed = new URL(raw);
      parsed.search = "";
      urls.add(parsed.toString());
    } catch {
      urls.add(raw.split("?")[0]);
    }
  };
  for (const asset of catalog) {
    if (!asset.urls) continue;
    addUrl(asset.urls.cover);
    addUrl(asset.urls.model);
    addUrl(asset.urls.install);
    if (asset.urls.outfits) {
      for (const entry of Object.values(asset.urls.outfits)) {
        addUrl(entry.model);
        addUrl(entry.install);
      }
    }
  }
  return urls;
}

async function uploadBlob(pathname, data, contentType) {
  return await put(pathname, data, {
    access: "public",
    addRandomSuffix: false,
    allowOverwrite: true,
    contentType,
    multipart: data.byteLength > MULTIPART_THRESHOLD,
  });
}

async function main() {
  await loadEnvFiles();

  if (!dryRun && !process.env.BLOB_READ_WRITE_TOKEN) {
    console.error("Missing BLOB_READ_WRITE_TOKEN.");
    console.error("");
    console.error("To set up Vercel Blob:");
    console.error("  1. Open your project in the Vercel Dashboard → Storage → Create Database → Blob.");
    console.error("  2. Copy the BLOB_READ_WRITE_TOKEN from the store's .env.local tab.");
    console.error("  3. Save it in .env.local at the repo root:");
    console.error("     BLOB_READ_WRITE_TOKEN=vercel_blob_rw_...");
    console.error("  4. Re-run: npm run blob:sync");
    process.exit(1);
  }

  let previousCatalog = [];
  if (existsSync(CATALOG_PATH)) {
    previousCatalog = JSON.parse(await readFile(CATALOG_PATH, "utf8"));
  }
  const previousById = new Map(previousCatalog.map((item) => [item.id, item]));

  if (!existsSync(ASSET_LIBRARY_DIR)) {
    console.error(`Local library directory not found: ${ASSET_LIBRARY_DIR}`);
    process.exit(1);
  }

  const dirEntries = await readdir(ASSET_LIBRARY_DIR, { withFileTypes: true });
  const assetDirs = dirEntries.filter((entry) => entry.isDirectory() && UUID_RE.test(entry.name));

  const nextCatalog = [];
  let uploadedAssets = 0;
  let skippedAssets = 0;
  let totalBytes = 0;
  let uploadedBytes = 0;

  for (const entry of assetDirs) {
    const assetDir = path.join(ASSET_LIBRARY_DIR, entry.name);
    const manifestPath = path.join(assetDir, "asset.json");
    if (!existsSync(manifestPath)) continue;

    const asset = normalizeAsset(JSON.parse(await readFile(manifestPath, "utf8")));
    const revDir = path.join(assetDir, asset.revision);
    const slug = assetSlug(asset.name);

    const coverPath = path.join(revDir, "cover");
    const hasCover = existsSync(coverPath);
    const coverData = hasCover ? await readFile(coverPath) : null;
    if (coverData) totalBytes += coverData.byteLength;

    const items = [];
    if (asset.outfits?.length) {
      for (const outfit of asset.outfits) {
        const modelPath = path.join(revDir, "outfits", outfit.id, "model");
        const installPath = path.join(revDir, "outfits", outfit.id, "install");
        const modelData = await readFile(modelPath);
        const installData = await readFile(installPath);
        totalBytes += modelData.byteLength + installData.byteLength;
        items.push({ outfitId: outfit.id, modelData, installData });
      }
    } else {
      const modelData = await readFile(path.join(revDir, "model"));
      const installData = await readFile(path.join(revDir, "install"));
      totalBytes += modelData.byteLength + installData.byteLength;
      items.push({ outfitId: null, modelData, installData });
    }

    const existing = previousById.get(asset.id);
    if (hasCompleteUrls(existing, asset, hasCover)) {
      skippedAssets += 1;
      nextCatalog.push({ ...asset, urls: existing.urls });
      console.log(`skip   ${asset.name} (revision ${asset.revision.slice(0, 8)} already synced)`);
      continue;
    }

    let assetBytes = coverData ? coverData.byteLength : 0;
    for (const item of items) {
      assetBytes += item.modelData.byteLength + item.installData.byteLength;
    }
    uploadedBytes += assetBytes;
    uploadedAssets += 1;

    if (dryRun) {
      console.log(
        `plan   ${asset.name} (${(assetBytes / 1048576).toFixed(2)} MB` +
          `${asset.outfits?.length ? `, ${asset.outfits.length} outfits` : ""}` +
          `${hasCover ? ", cover" : ""})`,
      );
      nextCatalog.push(asset);
      continue;
    }

    const urls = { model: "", install: "" };
    if (coverData) {
      const { contentType, ext } = detectCoverType(coverData);
      const coverBlob = await uploadBlob(`formbank/${asset.id}/${asset.revision}/cover.${ext}`, coverData, contentType);
      urls.cover = coverBlob.url;
    }

    if (asset.outfits?.length) {
      urls.outfits = {};
      for (const item of items) {
        const prefix = `formbank/${asset.id}/${asset.revision}/outfits/${item.outfitId}/${slug}-${item.outfitId}`;
        const modelBlob = await uploadBlob(`${prefix}.glb`, item.modelData, "model/gltf-binary");
        const installBlob = await uploadBlob(`${prefix}.zip`, item.installData, "application/zip");
        urls.outfits[item.outfitId] = { model: modelBlob.url, install: installBlob.downloadUrl };
      }
      const first = urls.outfits[asset.outfits[0].id];
      urls.model = first.model;
      urls.install = first.install;
    } else {
      const item = items[0];
      const prefix = `formbank/${asset.id}/${asset.revision}/${slug}`;
      const modelBlob = await uploadBlob(`${prefix}.glb`, item.modelData, "model/gltf-binary");
      const installBlob = await uploadBlob(`${prefix}.zip`, item.installData, "application/zip");
      urls.model = modelBlob.url;
      urls.install = installBlob.downloadUrl;
    }

    console.log(`upload ${asset.name} (${(assetBytes / 1048576).toFixed(2)} MB)`);
    nextCatalog.push({ ...asset, urls });
  }

  nextCatalog.sort((a, b) => b.updatedAt.localeCompare(a.updatedAt));

  if (!dryRun) {
    await writeFile(CATALOG_PATH, JSON.stringify(nextCatalog, null, 2) + "\n", "utf8");
  }

  const prevUrls = collectBlobUrls(previousCatalog);
  const nextUrls = collectBlobUrls(nextCatalog);
  const staleUrls = [...prevUrls].filter((url) => !nextUrls.has(url));

  if (prune && !dryRun && staleUrls.length > 0) {
    await del(staleUrls);
    console.log(`Pruned ${staleUrls.length} superseded blob(s).`);
  } else if (staleUrls.length > 0 && !dryRun) {
    console.log(`Tip: ${staleUrls.length} superseded blob(s) can be deleted after deploying by running: npm run blob:sync -- --prune`);
  }

  console.log("");
  console.log(
    `${dryRun ? "Dry run complete" : "Sync complete"}: ${nextCatalog.length} assets total ` +
      `(${uploadedAssets} ${dryRun ? "to upload" : "uploaded"}, ${skippedAssets} unchanged), ` +
      `${(totalBytes / 1048576).toFixed(1)} MB total` +
      `${uploadedAssets ? ` (${(uploadedBytes / 1048576).toFixed(1)} MB ${dryRun ? "pending" : "uploaded"})` : ""}.`,
  );
  if (!dryRun) {
    console.log("Next step: git add data/catalog.json && git commit -m \"Sync asset catalog\" && git push origin main");
  }
}

main().catch((error) => {
  console.error(error);
  process.exit(1);
});
