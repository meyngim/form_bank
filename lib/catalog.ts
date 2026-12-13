export const categories = ["Character", "Creature", "Prop", "Environment", "Other"] as const;
export const uploadLimit = 150 * 1024 * 1024;

export type Outfit = {
  id: string;
  name: string;
  hasBlend: boolean;
};

export type AssetUrls = {
  model: string;
  cover?: string;
  install: string;
  outfits?: Record<string, { model: string; install: string }>;
};

export type Asset = {
  id: string;
  revision: string;
  name: string;
  category: (typeof categories)[number];
  description: string;
  tags: string[];
  createdAt: string;
  updatedAt: string;
  outfits?: Outfit[];
  files: { model: string; blend?: string; extras?: string; cover?: string };
  urls?: AssetUrls;
};

export function assetSlug(name: string) {
  return name.toLowerCase().replace(/[^a-z0-9]+/g, "-").replace(/^-|-$/g, "") || "3d-asset";
}

export function assetFile(asset: Asset, kind: "model" | "cover" | "install", outfit?: string) {
  if (kind === "cover" && asset.urls?.cover) return asset.urls.cover;
  if (kind === "model") {
    const remote = outfit ? asset.urls?.outfits?.[outfit]?.model : asset.urls?.model;
    if (remote) return remote;
  }
  if (kind === "install") {
    const remote = outfit ? asset.urls?.outfits?.[outfit]?.install : asset.urls?.install;
    if (remote) return remote;
  }
  return `/api/assets/${asset.id}/${kind}?v=${asset.revision}${outfit ? `&outfit=${encodeURIComponent(outfit)}` : ""}`;
}
