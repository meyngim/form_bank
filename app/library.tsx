"use client";

import {
  ArrowDownToLine, ArrowRight, Box, ChevronDown, CodeXml, FileBox, Layers3,
  Moon, PackageOpen, Plus, Search, Shirt, Sun, Upload, X,
} from "lucide-react";
import dynamic from "next/dynamic";
import Link from "next/link";
import { useCallback, useEffect, useRef, useState, type FormEvent, type ReactNode } from "react";
import { assetFile, categories, uploadLimit, type Asset } from "@/lib/catalog";

const ModelPreview = dynamic(() => import("./model-preview"), {
  ssr: false,
  loading: () => <div className="preview-stage preview-message">Loading viewer…</div>,
});

type Panel = "upload" | "guide" | Asset | null;

function Modal({ title, children, onClose, wide, expanded, onCollapse }: {
  title: string;
  children: ReactNode;
  onClose: () => void;
  wide?: boolean;
  expanded?: boolean;
  onCollapse?: () => void;
}) {
  const ref = useRef<HTMLDialogElement>(null);
  useEffect(() => { ref.current?.showModal(); }, []);
  return (
    <dialog ref={ref} className={`modal${wide ? " modal-wide" : ""}${expanded ? " modal-expanded" : ""}`}
      aria-labelledby="dialog-title" onClose={onClose} onCancel={(event) => {
        if (expanded) {
          event.preventDefault();
          onCollapse?.();
        }
      }} onClick={(event) => { if (event.target === event.currentTarget) onClose(); }}>
      <div className="dialog-content">
        <div className="dialog-header">
          <h2 id="dialog-title">{title}</h2>
          <button type="button" className="icon-button" aria-label="Close dialog" onClick={onClose}><X size={19} /></button>
        </div>
        {children}
      </div>
    </dialog>
  );
}

function UploadForm({ onSave, onClose }: { onSave: (asset: Asset) => void; onClose: () => void }) {
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const [modelName, setModelName] = useState("");

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const form = new FormData(event.currentTarget);
    const size = [...form.values()].reduce((total, value) => total + (typeof value === "string" ? 0 : value.size), 0);
    if (size > uploadLimit) {
      setError("The combined files must be 150 MB or smaller.");
      return;
    }
    setBusy(true);
    setError("");
    try {
      const response = await fetch("/api/assets", { method: "POST", body: form, headers: { "X-Asset-Library": "1" } });
      const data = await response.json();
      if (!response.ok) throw new Error(data.error);
      onSave(data);
    } catch (failure) {
      setError(failure instanceof Error ? failure.message : "Upload failed. Try again.");
    } finally {
      setBusy(false);
    }
  }

  return (
    <form className="upload-form" onSubmit={submit}>
      <p className="muted">Add a GLB for preview and include any source files you want in the install package.</p>
      <label>Asset name<input name="name" placeholder="e.g. Studio character" required maxLength={100} /></label>
      <fieldset className="category-picker">
        <legend>Category</legend>
        <div className="category-options">
          {categories.map((category, index) => (
            <label className="category-option" key={category}>
              <input className="sr-only" type="radio" name="category" value={category} defaultChecked={index === 0} />
              <span>{category}</span>
            </label>
          ))}
        </div>
      </fieldset>
      <label>Description <span className="optional">Optional</span><textarea name="description" rows={2} maxLength={1500} placeholder="Notes on materials, rigging, or intended use" /></label>
      <label>Tags <span className="optional">Optional</span><input name="tags" maxLength={240} placeholder="rigged, stylized, animated" /></label>
      <label className="file-zone"><Upload size={20} /><span>{modelName || "Choose a GLB model"}<small>Self-contained .glb required</small></span>
        <input aria-label="GLB model" type="file" name="model" accept=".glb" required onChange={(event) => setModelName(event.target.files?.[0]?.name ?? "")} />
      </label>
      <details className="optional-files">
        <summary><ChevronDown size={16} />Optional source files and cover</summary>
        <label>Blender source (.blend)<input type="file" name="blend" accept=".blend" /></label>
        <label>Companion files (.zip)<input type="file" name="extras" accept=".zip" /></label>
        <label>Cover image (.png, .jpg, .webp)<input type="file" name="cover" accept=".png,.jpg,.jpeg,.webp" /></label>
      </details>
      {error && <p className="error" role="alert">{error}</p>}
      <div className="dialog-actions">
        <span className="muted">150 MB total per upload</span>
        <button type="button" className="button secondary" onClick={onClose}>Cancel</button>
        <button type="submit" className="button primary" disabled={busy}><Upload size={16} />{busy ? "Uploading…" : "Upload asset"}</button>
      </div>
    </form>
  );
}

function AgentGuide() {
  return (
    <div className="guide">
      <p className="muted">Upload files from an agent or terminal to the same local library.</p>
      <h3>Publish an asset</h3>
      <pre>{`curl -fsS http://localhost:3000/api/assets \\
  -H 'X-Asset-Library: 1' \\
  -F 'name=Studio character' \\
  -F 'category=Character' \\
  -F 'model=@character.glb' \\
  -F 'blend=@character.blend'`}</pre>
      <p>Optional fields include <code>description</code>, comma-separated <code>tags</code>, <code>blend</code>, <code>extras</code> and <code>cover</code>.</p>
      <h3>Update an asset</h3>
      <p>Find its ID with <code>GET /api/assets</code>. Send the same upload command with <code>-F &apos;id=ASSET_ID&apos;</code> and the full set of current files and metadata, then refresh the library.</p>
      <h3>Publish outfits</h3>
      <p>Pass <code>outfits</code> as a JSON array of objects with an <code>id</code> and <code>name</code>. The first outfit uses the standard <code>model</code> and <code>blend</code> fields. For each additional outfit, pass <code>outfit.ID.model</code> and optionally <code>outfit.ID.blend</code>.</p>
    </div>
  );
}

function AssetDetails({ asset, onClose }: { asset: Asset; onClose: () => void }) {
  const [expanded, setExpanded] = useState(false);
  const [selected, setSelected] = useState(asset.outfits?.[0]?.id ?? "");
  const outfit = asset.outfits?.find((item) => item.id === selected);
  const previewUrl = assetFile(asset, "model", outfit?.id);

  return (
    <Modal title={asset.name} wide expanded={expanded} onCollapse={() => setExpanded(false)} onClose={onClose}>
      <div className="asset-details">
        <ModelPreview key={previewUrl} url={previewUrl} name={outfit ? `${asset.name} in ${outfit.name}` : asset.name}
          expanded={expanded} onToggleExpanded={() => setExpanded((value) => !value)} />
        <div className="asset-info">
          <div className="tags"><span>{asset.category}</span>{asset.tags.map((tag) => <span key={tag}>{tag}</span>)}</div>
          {asset.description && <p className="description">{asset.description}</p>}
          {asset.outfits && (
            <fieldset className="outfit-picker">
              <legend><Shirt size={16} /> Outfit</legend>
              <div className="outfit-options">
                {asset.outfits.map((item) => (
                  <label key={item.id} className="outfit-option">
                    <input type="radio" name="preview-outfit" value={item.id} checked={item.id === selected} onChange={() => setSelected(item.id)} />
                    <span>{item.name}</span>
                  </label>
                ))}
              </div>
            </fieldset>
          )}
          <h3>Package contents</h3>
          <ul className="package-list">
            <li>
              <FileBox size={17} aria-hidden="true" />
              <div className="package-file">
                <div className="package-file-heading"><span className="package-filename">model.glb</span><span className="package-badge">Remotion / R3F</span></div>
                <span className="package-file-description">Use the model and its animations in a 3D scene.</span>
              </div>
            </li>
            {(outfit ? outfit.hasBlend : asset.files.blend) && (
              <li>
                <FileBox size={17} aria-hidden="true" />
                <div className="package-file">
                  <div className="package-file-heading"><span className="package-filename">model.blend</span><span className="package-badge">Blender</span></div>
                  <span className="package-file-description">Open the editable source to customize the asset.</span>
                </div>
              </li>
            )}
            {asset.files.extras && (
              <li>
                <FileBox size={17} aria-hidden="true" />
                <div className="package-file">
                  <div className="package-file-heading"><span className="package-filename">extras.zip</span><span className="package-badge package-badge-neutral">Extras</span></div>
                  <span className="package-file-description">Extract for any included companion files.</span>
                </div>
              </li>
            )}
            <li>
              <FileBox size={17} aria-hidden="true" />
              <div className="package-file">
                <div className="package-file-heading"><span className="package-filename">README.md</span><span className="package-badge package-badge-neutral">Guide</span></div>
                <span className="package-file-description">Read the package and setup instructions.</span>
              </div>
            </li>
          </ul>
          <a className="button primary" href={assetFile(asset, "install", outfit?.id)} download><ArrowDownToLine size={17} />{outfit ? `Download ${outfit.name}` : "Install package"}</a>
          <p className="muted package-note">{outfit ? "The ZIP contains the selected outfit and setup instructions." : "Downloads a ZIP with files and setup instructions."}</p>
        </div>
      </div>
    </Modal>
  );
}

export default function Library({ readOnly = false }: { readOnly?: boolean }) {
  const [assets, setAssets] = useState<Asset[]>([]);
  const [loading, setLoading] = useState(true);
  const [attempt, setAttempt] = useState(0);
  const [loadError, setLoadError] = useState(false);
  const [panel, setPanel] = useState<Panel>(null);
  const [query, setQuery] = useState("");
  const [category, setCategory] = useState("");
  const [workflow, setWorkflow] = useState("");
  const [sort, setSort] = useState("recent");
  const [notice, setNotice] = useState("");
  const close = useCallback(() => setPanel(null), []);

  const load = useCallback(async (signal?: AbortSignal) => {
    const response = await fetch("/api/assets", { cache: "no-store", signal });
    if (!response.ok) throw new Error("Could not load");
    return await response.json() as Asset[];
  }, []);

  useEffect(() => {
    const controller = new AbortController();
    load(controller.signal).then((current) => {
      if (!controller.signal.aborted) setAssets(current);
    }).catch(() => {
      if (!controller.signal.aborted) setLoadError(true);
    }).finally(() => {
      if (!controller.signal.aborted) setLoading(false);
    });
    return () => controller.abort();
  }, [load, attempt]);

  const visible = assets.filter((asset) => {
    const keywords = `${asset.name} ${asset.description} ${asset.tags.join(" ")}`.toLowerCase();
    return keywords.includes(query.trim().toLowerCase()) && (!category || asset.category === category) &&
      (workflow !== "blend" || !!(asset.files.blend || asset.outfits?.some((item) => item.hasBlend)));
  }).sort((a, b) => sort === "name" ? a.name.localeCompare(b.name) : b.updatedAt.localeCompare(a.updatedAt));

  const filtered = !!(query.trim() || category || workflow);
  const openUpload = () => setPanel("upload");
  const clearFilters = () => { setQuery(""); setCategory(""); setWorkflow(""); };

  function toggleTheme() {
    const html = document.documentElement;
    const dark = html.dataset.theme ? html.dataset.theme === "dark" : matchMedia("(prefers-color-scheme: dark)").matches;
    html.dataset.theme = dark ? "light" : "dark";
    try { localStorage.setItem("formbank-theme", html.dataset.theme); } catch { /* keep session theme */ }
  }

  function saved(asset: Asset) {
    setAssets((current) => [asset, ...current.filter((item) => item.id !== asset.id)]);
    clearFilters();
    setLoadError(false);
    setNotice(`${asset.name} was added to the library.`);
    setPanel(asset);
  }

  return (
    <>
      <header className="topbar">
        <div className="shell topbar-inner">
          <Link className="brand" href="/"><span className="brand-icon"><Box size={19} strokeWidth={2.2} /></span>Formbank<span className="brand-period">.</span></Link>
          <nav className="top-actions" aria-label="Library tools">
            {!readOnly && (
              <button className="button guide-button" aria-label="Agent guide" onClick={() => setPanel("guide")}><CodeXml size={17} /><span>Agent guide</span></button>
            )}
            <button className="icon-button theme-button" aria-label="Switch color theme" title="Switch color theme" onClick={toggleTheme}><Moon size={18} className="moon" /><Sun size={18} className="sun" /></button>
            {!readOnly && (
              <button className="button primary header-upload" onClick={openUpload}><Plus size={18} /><span>Upload asset</span></button>
            )}
          </nav>
        </div>
      </header>

      <main className="shell">
        <section className="hero" aria-labelledby="hero-title">
          <div className="hero-art" aria-hidden="true">
            <div className="art-grid" /><div className="orbit orbit-outer" /><div className="orbit orbit-middle" /><div className="orbit orbit-inner" />
            <div className="orbit orbit-diagonal" /><div className="art-axis axis-y" /><div className="art-axis axis-x" />
            <i className="art-point point-one" /><i className="art-point point-two" /><i className="art-point point-three" />
            <div className="art-core"><Box strokeWidth={0.9} /></div>
          </div>
          <div className="hero-copy">
            <p className="eyebrow"><Layers3 size={15} /> Personal asset library</p>
            <h1 id="hero-title">Your 3D library.</h1>
            <p className="hero-description">Preview and organize your 3D assets for Blender and Remotion.</p>
            <div className="hero-formats"><span><Box size={13} /> Blender</span><span><CodeXml size={14} /> Remotion / R3F</span></div>
          </div>
        </section>

        <section className="collection" aria-labelledby="collection-title">
          <div className="collection-heading">
            <div><h2 id="collection-title">Collection</h2><p className="muted">{loadError ? "Library unavailable" : loading ? "Loading assets…" : `${visible.length}${filtered ? ` of ${assets.length}` : ""} ${(filtered ? assets.length : visible.length) === 1 ? "asset" : "assets"}`}</p></div>
            <label className="select-wrap sort-select"><span className="sr-only">Sort assets</span><select value={sort} onChange={(event) => setSort(event.target.value)}><option value="recent">Recently updated</option><option value="name">Name A–Z</option></select><ChevronDown size={15} /></label>
          </div>
          <div className="filters">
            <label className="search"><Search size={18} /><span className="sr-only">Search assets</span><input type="search" placeholder="Search assets…" value={query} onChange={(event) => setQuery(event.target.value)} /></label>
            <label className="select-wrap"><span className="sr-only">Filter by category</span><select value={category} onChange={(event) => setCategory(event.target.value)}><option value="">All categories</option>{categories.map((item) => <option key={item}>{item}</option>)}</select><ChevronDown size={15} /></label>
            <label className="select-wrap"><span className="sr-only">Filter by format</span><select value={workflow} onChange={(event) => setWorkflow(event.target.value)}><option value="">All formats</option><option value="blend">Blender source</option><option value="glb">GLB / Remotion</option></select><ChevronDown size={15} /></label>
          </div>
          {loading || loadError || !visible.length ? (
            <div className="empty" aria-live="polite">
              <div className="empty-icon">{filtered && !loadError ? <Search size={27} strokeWidth={1.5} /> : <PackageOpen size={30} strokeWidth={1.5} />}</div>
              <h3>{loading ? "Loading your library" : loadError ? "Couldn’t load the collection" : filtered ? "No matching assets" : "Your collection is empty"}</h3>
              {!loading && <p>{loadError ? "Try connecting to the local library again." : filtered ? "Try a different search or clear your filters." : readOnly ? "No assets have been published yet." : "Upload a GLB to preview it here. You can include Blender source files and extras in the same package."}</p>}
              {!loading && (loadError ? <button className="button secondary" onClick={() => { setLoading(true); setLoadError(false); setAttempt((current) => current + 1); }}>Retry</button> : filtered ? <button className="button secondary" onClick={clearFilters}>Clear filters</button> : !readOnly && <button className="button primary" onClick={openUpload}><Plus size={17} /> Upload first asset</button>)}
            </div>
          ) : (
            <div className="asset-grid">
              {visible.map((asset) => (
                <article className="asset-card" key={asset.id}>
                  <button className="card-preview" onClick={() => setPanel(asset)} aria-label={`Preview ${asset.name}`}>
                    {asset.files.cover ? (
                      /* eslint-disable-next-line @next/next/no-img-element */
                      <img src={assetFile(asset, "cover")} alt="" loading="lazy" />
                    ) : <Box size={44} strokeWidth={1} />}
                  </button>
                  <div className="card-body">
                    <div className="tags"><span>{asset.category}</span><span>GLB</span>{asset.files.blend && <span>BLEND</span>}{asset.outfits && <span>{asset.outfits.length} outfits</span>}</div>
                    <h3>{asset.name}</h3>
                    <div className="card-actions">
                      {asset.outfits ? (
                        <button className="button secondary" onClick={() => setPanel(asset)}><Shirt size={16} />Preview outfits</button>
                      ) : (
                        <>
                          <button className="button secondary" onClick={() => setPanel(asset)}>Preview <ArrowRight size={15} /></button>
                          <a className="button secondary" href={assetFile(asset, "install")} download><ArrowDownToLine size={16} /> Install</a>
                        </>
                      )}
                    </div>
                  </div>
                </article>
              ))}
            </div>
          )}
          <p className="sr-only" role="status">{notice}</p>
        </section>

        <footer className="footer"><span><i /> {readOnly ? "Hosted on Vercel" : "Stored on this computer"}</span>{!readOnly && <button onClick={() => setPanel("guide")}>Agent publishing guide <ArrowRight size={14} /></button>}</footer>
      </main>

      {!readOnly && panel === "upload" && <Modal title="Upload an asset" onClose={close}><UploadForm onSave={saved} onClose={close} /></Modal>}
      {!readOnly && panel === "guide" && <Modal title="Agent publishing guide" onClose={close}><AgentGuide /></Modal>}
      {panel && typeof panel === "object" && <AssetDetails asset={panel} onClose={close} />}
    </>
  );
}
