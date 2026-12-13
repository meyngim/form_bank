# Formbank

An English-language, local 3D asset catalog for a personal Blender and Remotion workflow.

## Start

```sh
npm install
npm run dev
```

Open [the local library](http://localhost:3000/). The app uses loopback by default and has no account system. Uploads are stored in `.asset-library` next to `package.json`. Set `ASSET_LIBRARY_DIR` before starting the app to use another folder. Back up that folder to keep your collection and saved revisions.

## Add and install assets

Use **Upload asset** and select a self-contained glTF 2.0 `.glb` file. You can also supply a packed `.blend`, a companion ZIP, and a cover image. Export with standard textures and without Draco or KTX2 compression for the browser preview. The combined file limit is 150 MB.

**Preview** opens the orbitable viewer and provides an animation selector for GLBs with animation clips. **Install** downloads a ZIP with the GLB, any supplied Blender source or companion files, and setup instructions. Extract it into the project where you want to use it.

## Publish from an agent

```sh
curl -fsS http://localhost:3000/api/assets \
  -H 'X-Asset-Library: 1' \
  -F 'name=Studio character' \
  -F 'category=Character' \
  -F 'description=Character with a packed Blender source' \
  -F 'tags=rigged,stylized' \
  -F 'model=@character.glb' \
  -F 'blend=@character.blend'
```

Categories are `Character`, `Creature`, `Prop`, `Environment`, and `Other`. Optional fields are `description`, `tags`, `blend`, `extras` (ZIP), and `cover` (PNG, JPEG, or WebP). The response contains the stable `id` and a `revision`.

Read `GET /api/assets` to list IDs. To update an entry, include `-F 'id=ASSET_ID'` and pass the full new package and metadata. Each update retains a revision on disk, and the library shows the latest manifest after refresh.

[Remotion ThreeCanvas setup](https://www.remotion.dev/docs/three-canvas)

## Publish to Vercel & share with teammates

Large 3D assets (`.glb`, cover images, and install `.zip` bundles) are hosted in **Vercel Blob**, while `data/catalog.json` stores the published metadata and CDN URLs in Git.

1. In your Vercel project dashboard, go to **Storage → Create Database → Blob** and create a public Blob store.
2. Copy `BLOB_READ_WRITE_TOKEN` into `.env.local` in the project root:
   ```sh
   BLOB_READ_WRITE_TOKEN=vercel_blob_rw_...
   ```
3. Upload local assets as usual, then sync them to Vercel Blob and update `data/catalog.json`:
   ```sh
   npm run blob:sync
   ```
4. Commit and push `data/catalog.json` so Vercel auto-deploys (and teammates who clone the repo see the published assets immediately):
   ```sh
   git add data/catalog.json
   git commit -m "Sync asset catalog"
   git push origin main
   ```

To delete old blobs left behind by updated or removed revisions after deploying, run `npm run blob:sync -- --prune`.

### Outfit variants

Add an `outfits` field containing a JSON array of two to eight objects with `id` and `name` fields. Each ID is a unique lowercase slug. The first outfit uses the standard `model` and optional `blend` fields. Supply each additional GLB as `outfit.ID.model` and its optional Blender file as `outfit.ID.blend`. The cover and companion ZIP are shared. On the asset's preview, the outfit selector changes both the model and the install package.
