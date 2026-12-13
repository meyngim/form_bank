import { connection } from "next/server";
import { uploadLimit } from "@/lib/catalog";
import { isReadOnly, listAssets, saveAsset, UploadError } from "@/lib/storage";

export async function GET() {
  await connection();
  return Response.json(await listAssets(), { headers: { "Cache-Control": "no-store" } });
}

export async function POST(request: Request) {
  if (isReadOnly()) {
    return Response.json(
      { error: "Uploads are disabled on this read-only deployment. Upload locally and run npm run blob:sync." },
      { status: 403 },
    );
  }
  if (request.headers.get("X-Asset-Library") !== "1") {
    return Response.json({ error: "Missing X-Asset-Library header." }, { status: 403 });
  }
  const maxBody = uploadLimit + 1024 * 1024;
  if (Number(request.headers.get("Content-Length")) > maxBody) {
    return Response.json({ error: "The combined files must be 150 MB or smaller." }, { status: 413 });
  }

  let bytes = 0;
  let tooLarge = false;
  const stream = request.body?.pipeThrough(new TransformStream<Uint8Array, Uint8Array>({
    transform(chunk, controller) {
      bytes += chunk.byteLength;
      if (bytes > maxBody) {
        tooLarge = true;
        controller.error(new Error("Upload limit exceeded"));
        return;
      }
      controller.enqueue(chunk);
    },
  }));

  let form: FormData;
  try {
    form = await new Response(stream, { headers: { "Content-Type": request.headers.get("Content-Type") ?? "" } }).formData();
  } catch {
    return Response.json(
      { error: tooLarge ? "The combined files must be 150 MB or smaller." : "Send a valid multipart upload." },
      { status: tooLarge ? 413 : 400 },
    );
  }

  try {
    return Response.json(await saveAsset(form), { status: form.has("id") ? 200 : 201 });
  } catch (error) {
    if (error instanceof UploadError) return Response.json({ error: error.message }, { status: error.status });
    console.error("Saving asset failed", error);
    return Response.json({ error: "The asset could not be saved to the local library." }, { status: 500 });
  }
}
