import { randomUUID } from "node:crypto";
import { link, mkdir, readFile, readdir, rename, rm, writeFile } from "node:fs/promises";
import path from "node:path";
import { strToU8, zipSync } from "fflate";
import publishedCatalogRaw from "@/data/catalog.json";
import { categories, uploadLimit, type Asset } from "./catalog";

const root = process.env.ASSET_LIBRARY_DIR || path.join(process.cwd(), ".asset-library");
export const isId = (value: string) => /^[a-f0-9]{8}(?:-[a-f0-9]{4}){3}-[a-f0-9]{12}$/.test(value);

export const isOutfitId = (value: string) => /^[a-z0-9]+(?:-[a-z0-9]+)*$/.test(value) && value.length <= 40;

export const isReadOnly = () => process.env.VERCEL === "1";

function normalizeFileEntry(value: unknown): string | undefined {
  if (typeof value === "string") return value || undefined;
  if (value && typeof value === "object" && "filename" in value && typeof value.filename === "string") {
    return value.filename || undefined;
  }
  return undefined;
}

function normalizeAsset(raw: Asset): Asset {
  const files = raw.files ?? { model: "model.glb" };
  return {
    ...raw,
    files: {
      model: normalizeFileEntry(files.model) ?? "model.glb",
      blend: normalizeFileEntry(files.blend),
      extras: normalizeFileEntry(files.extras),
      cover: normalizeFileEntry(files.cover),
    },
  };
}

export function listPublishedAssets(): Asset[] {
  return (publishedCatalogRaw as Asset[]).map(normalizeAsset);
}

export function findPublishedAsset(id: string): Asset | null {
  return listPublishedAssets().find((asset) => asset.id === id) ?? null;
}

export class UploadError extends Error {
  constructor(message: string, public status = 400) {
    super(message);
  }
}

export async function readAsset(id: string): Promise<Asset | null> {
  if (!isId(id)) return null;
  if (isReadOnly()) return findPublishedAsset(id);
  try {
    const raw = JSON.parse(await readFile(/*turbopackIgnore: true*/ path.join(/*turbopackIgnore: true*/ root, id, "asset.json"), "utf8")) as Asset;
    return normalizeAsset(raw);
  } catch (error) {
    const code = (error as NodeJS.ErrnoException).code;
    if (code === "ENOENT" || code === "EROFS" || code === "EACCES") {
      return findPublishedAsset(id);
    }
    throw error;
  }
}

export async function listAssets() {
  const map = new Map<string, Asset>();
  for (const asset of listPublishedAssets()) {
    map.set(asset.id, asset);
  }
  if (!isReadOnly()) {
    try {
      const entries = await readdir(/*turbopackIgnore: true*/ root, { withFileTypes: true });
      const localAssets = await Promise.all(
        entries
          .filter((entry) => entry.isDirectory() && isId(entry.name))
          .map(async (entry) => {
            try {
              const raw = JSON.parse(
                await readFile(/*turbopackIgnore: true*/ path.join(/*turbopackIgnore: true*/ root, entry.name, "asset.json"), "utf8"),
              ) as Asset;
              return normalizeAsset(raw);
            } catch (error) {
              const code = (error as NodeJS.ErrnoException).code;
              if (code === "ENOENT" || code === "EROFS" || code === "EACCES") return null;
              throw error;
            }
          }),
      );
      for (const asset of localAssets) {
        if (asset) map.set(asset.id, asset);
      }
    } catch (error) {
      const code = (error as NodeJS.ErrnoException).code;
      if (code !== "ENOENT" && code !== "EROFS" && code !== "EACCES") throw error;
    }
  }
  return [...map.values()].sort((a, b) => b.updatedAt.localeCompare(a.updatedAt));
}

function readText(form: FormData, field: string, max: number) {
  const value = form.get(field);
  if (value === null) return "";
  if (typeof value !== "string" || value.trim().length > max) {
    throw new UploadError(`${field} must be at most ${max} characters.`);
  }
  return value.trim();
}

function readUpload(form: FormData, field: string, extensions: string[]) {
  const value = form.get(field);
  if (value === null || (value instanceof File && !value.size && !value.name)) return;
  if (!(value instanceof File) || !value.size || !extensions.includes(path.extname(value.name).toLowerCase())) {
    throw new UploadError(`Choose a ${extensions.join(" or ")} file for ${field}.`);
  }
  return value;
}

function validateModel(data: Buffer) {
  const invalid = new UploadError("Choose a valid, self-contained glTF 2.0 (.glb) file.");
  if (data.length < 20 || data.toString("ascii", 0, 4) !== "glTF" || data.readUInt32LE(4) !== 2 ||
      data.readUInt32LE(8) !== data.length || data.toString("ascii", 16, 20) !== "JSON") throw invalid;
  const end = 20 + data.readUInt32LE(12);
  if (end > data.length) throw invalid;
  try {
    const manifest = JSON.parse(data.toString("utf8", 20, end));
    if (manifest?.asset?.version !== "2.0") throw invalid;
    for (const item of [...(manifest.buffers ?? []), ...(manifest.images ?? [])]) {
      if (item.uri !== undefined && (typeof item.uri !== "string" || !item.uri.startsWith("data:"))) throw invalid;
    }
    if (manifest.extensionsRequired?.some((extension: string) => ["KHR_draco_mesh_compression", "KHR_texture_basisu"].includes(extension))) {
      throw new UploadError("Export the GLB without Draco geometry or KTX2 texture compression for this viewer.");
    }
  } catch (error) {
    if (error instanceof UploadError) throw error;
    throw invalid;
  }
}

function coverType(data: Buffer) {
  if (data.subarray(0, 8).equals(Buffer.from([137, 80, 78, 71, 13, 10, 26, 10]))) return "image/png";
  if (data[0] === 255 && data[1] === 216 && data[2] === 255) return "image/jpeg";
  if (data.toString("ascii", 0, 4) === "RIFF" && data.toString("ascii", 8, 12) === "WEBP") return "image/webp";
  throw new UploadError("Choose a PNG, JPEG, or WebP cover image.");
}

function packageNotes(asset: Asset, hasBlend: boolean, outfit?: string) {
  return `# ${asset.name}

${outfit ? `Outfit: ${outfit}\n\n` : ""}${asset.description}

## Blender

${hasBlend ? "Open model.blend to edit the original scene." : "Use File → Import → glTF 2.0 and select model.glb."}
After editing, export a new self-contained GLB with textures included.

## Remotion + React Three Fiber

1. Copy model.glb into your Remotion project's public folder.
2. Inside a component rendered by ThreeCanvas from @remotion/three, load staticFile("model.glb") with useGLTF from @react-three/drei, then render <primitive object={scene} />.
3. Drive motion from useCurrentFrame() so it renders consistently when scrubbing and exporting.

https://www.remotion.dev/docs/three-canvas

${asset.files.extras ? "Companion files are included in extras.zip. Extract them as required by your project.\n" : ""}`;
}

function readOutfits(form: FormData, model: File, blend?: File) {
  const input = readText(form, "outfits", 4096);
  if (!input) return [];
  let entries: unknown;
  try {
    entries = JSON.parse(input);
  } catch {
    throw new UploadError("Outfits must be a JSON array of IDs and names.");
  }
  if (!Array.isArray(entries) || entries.length < 2 || entries.length > 8) {
    throw new UploadError("Supply between two and eight outfits.");
  }
  const ids = new Set<string>();
  return entries.map((entry, index) => {
    const { id, name } = entry ?? {};
    if (typeof id !== "string" || !isOutfitId(id) || ids.has(id) ||
        typeof name !== "string" || !name.trim() || name.trim().length > 60) {
      throw new UploadError("Give each outfit a unique lowercase ID and a name of up to 60 characters.");
    }
    ids.add(id);
    const outfitModel = index === 0 ? model : readUpload(form, `outfit.${id}.model`, [".glb"]);
    const outfitBlend = index === 0 ? blend : readUpload(form, `outfit.${id}.blend`, [".blend"]);
    if (!outfitModel) throw new UploadError(`A self-contained GLB is required for ${name.trim()}.`);
    return { id, name: name.trim(), model: outfitModel, blend: outfitBlend };
  });
}

async function writePackage(directory: string, asset: Asset, model: File, blend?: File, extras?: Uint8Array, outfit?: string) {
  const modelData = Buffer.from(await model.arrayBuffer());
  validateModel(modelData);
  const bundle: Record<string, Uint8Array> = {
    "model.glb": modelData,
    "README.md": strToU8(packageNotes(asset, !!blend, outfit)),
  };
  if (blend) bundle["model.blend"] = new Uint8Array(await blend.arrayBuffer());
  if (extras) bundle["extras.zip"] = extras;

  await mkdir(directory, { recursive: true });
  await writeFile(path.join(directory, "model"), modelData);
  await writeFile(path.join(directory, "install"), zipSync(bundle, { level: 0 }));
}

export async function saveAsset(form: FormData) {
  if (isReadOnly()) {
    throw new UploadError("Uploads are disabled on this read-only deployment. Upload locally and run npm run blob:sync.", 403);
  }
  await mkdir(root, { recursive: true });
  const id = readText(form, "id", 36);
  const previous = id ? await readAsset(id) : null;
  if (id && !previous) throw new UploadError("Asset ID was not found.", 404);
  const name = readText(form, "name", 100);
  const category = categories.find((value) => value === readText(form, "category", 24));
  if (!name || !category) throw new UploadError("Enter an asset name and select a category.");
  const description = readText(form, "description", 1500);
  const tags = [...new Set(readText(form, "tags", 240).split(",").map((tag) => tag.trim()).filter(Boolean))];

  const model = readUpload(form, "model", [".glb"]);
  const blend = readUpload(form, "blend", [".blend"]);
  const extras = readUpload(form, "extras", [".zip"]);
  const cover = readUpload(form, "cover", [".jpg", ".jpeg", ".png", ".webp"]);
  if (!model) throw new UploadError("A self-contained GLB is required.");
  const outfits = readOutfits(form, model, blend);
  const modelSize = outfits.length
    ? outfits.reduce((total, outfit) => total + outfit.model.size + (outfit.blend?.size ?? 0), 0)
    : model.size + (blend?.size ?? 0);
  if (modelSize + (extras?.size ?? 0) + (cover?.size ?? 0) > uploadLimit) {
    throw new UploadError("The combined files must be 150 MB or smaller.", 413);
  }

  const extrasData = extras ? new Uint8Array(await extras.arrayBuffer()) : undefined;
  const coverData = cover ? Buffer.from(await cover.arrayBuffer()) : undefined;
  if (coverData) coverType(coverData);
  const now = new Date().toISOString();
  const asset: Asset = {
    id: previous?.id ?? randomUUID(), revision: randomUUID(), name, category, description, tags,
    createdAt: previous?.createdAt ?? now, updatedAt: now,
    outfits: outfits.length ? outfits.map((outfit) => ({ id: outfit.id, name: outfit.name, hasBlend: !!outfit.blend })) : undefined,
    files: { model: model.name, blend: blend?.name, extras: extras?.name, cover: cover?.name },
  };
  const directory = path.join(/*turbopackIgnore: true*/ root, asset.id);
  const revisionDirectory = path.join(/*turbopackIgnore: true*/ directory, asset.revision);
  const nextManifest = path.join(directory, `${asset.revision}.json`);
  await mkdir(revisionDirectory, { recursive: true });
  try {
    if (outfits.length) {
      for (const outfit of outfits) {
        const outfitDirectory = path.join(revisionDirectory, "outfits", outfit.id);
        await writePackage(outfitDirectory, asset, outfit.model, outfit.blend, extrasData, outfit.name);
      }
      const defaultDirectory = path.join(revisionDirectory, "outfits", outfits[0].id);
      await link(path.join(defaultDirectory, "model"), path.join(revisionDirectory, "model"));
      await link(path.join(defaultDirectory, "install"), path.join(revisionDirectory, "install"));
    } else {
      await writePackage(revisionDirectory, asset, model, blend, extrasData);
    }
    if (coverData) await writeFile(path.join(revisionDirectory, "cover"), coverData);
    await writeFile(nextManifest, JSON.stringify(asset, null, 2));
    await rename(nextManifest, path.join(directory, "asset.json"));
  } catch (error) {
    await Promise.allSettled([rm(revisionDirectory, { recursive: true, force: true }), rm(nextManifest, { force: true })]);
    throw error;
  }
  return asset;
}

export async function readAssetFile(asset: Asset, kind: "model" | "cover" | "install", revision = asset.revision, outfit?: string) {
  const folder = path.join(/*turbopackIgnore: true*/ root, asset.id, revision);
  const file = outfit ? path.join(folder, "outfits", outfit, kind) : path.join(folder, kind);
  try {
    const data = await readFile(/*turbopackIgnore: true*/ file);
    return { data, type: kind === "cover" ? coverType(data) : kind === "model" ? "model/gltf-binary" : "application/zip" };
  } catch (error) {
    if ((error as NodeJS.ErrnoException).code === "ENOENT") return null;
    throw error;
  }
}
