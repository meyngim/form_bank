import { assetSlug } from "@/lib/catalog";
import { isId, isOutfitId, isReadOnly, readAsset, readAssetFile } from "@/lib/storage";

export async function GET(request: Request, { params }: { params: Promise<{ id: string; kind: string }> }) {
  const { id, kind } = await params;
  const query = new URL(request.url).searchParams;
  const revision = query.get("v") ?? undefined;
  const outfit = query.get("outfit") ?? undefined;
  if ((kind !== "model" && kind !== "cover" && kind !== "install") ||
      (revision !== undefined && !isId(revision)) ||
      (outfit !== undefined && (!isOutfitId(outfit) || kind === "cover"))) {
    return new Response(null, { status: 404 });
  }
  const asset = await readAsset(id);
  if (!asset) return new Response(null, { status: 404 });

  const file = !isReadOnly() ? await readAssetFile(asset, kind, revision, outfit) : null;
  if (!file) {
    const remoteUrl = kind === "cover"
      ? asset.urls?.cover
      : outfit
        ? asset.urls?.outfits?.[outfit]?.[kind]
        : asset.urls?.[kind];
    if (remoteUrl) return Response.redirect(remoteUrl, 307);
    return new Response(null, { status: 404 });
  }

  const headers = new Headers({
    "Content-Type": file.type,
    "Content-Length": String(file.data.length),
    "X-Content-Type-Options": "nosniff",
    "Cache-Control": revision ? "private, max-age=31536000, immutable" : "no-store",
  });
  if (kind === "install") {
    const slug = assetSlug(asset.name);
    headers.set("Content-Disposition", `attachment; filename="${slug}${outfit ? `-${outfit}` : ""}.zip"`);
  }
  return new Response(new Uint8Array(file.data), { headers });
}
