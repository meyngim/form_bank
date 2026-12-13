export const categories = ["Character", "Creature", "Prop", "Environment", "Other"] as const;
export const uploadLimit = 150 * 1024 * 1024;

export type Outfit = {
  id: string;
  name: string;
  hasBlend: boolean;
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
};

export function assetFile(asset: Asset, kind: "model" | "cover" | "install", outfit?: string) {
  return `/api/assets/${asset.id}/${kind}?v=${asset.revision}${outfit ? `&outfit=${encodeURIComponent(outfit)}` : ""}`;
}
