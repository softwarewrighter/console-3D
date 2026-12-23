//! Spot the differences, in the browser.
//!
//! One photo of real equipment beside our model rendered from a matching
//! camera: the latest revision (interactive, with fixes) and, right of it, the
//! prior revision the last feedback was given on, also interactive; each view
//! orbits on its own. Press on the photo to start a circle; drag to size it; describe
//! the difference. Download saves one small text file, `<timestamp>.txt`: the
//! photo's ID and hash, the circle's center and radius, and the description,
//! enough to redraw the circle on the same photo without sending the image.
//! Prev and Next step through each model's photos, then on to the next model.

use std::rc::Rc;

use spot_core::{place, report, Circle, Manifest, Stamp, Step};
use wasm_bindgen::prelude::*;
use wasm_bindgen::{JsCast, JsValue};
use wasm_bindgen_futures::JsFuture;
use web_sys::{
    HtmlAnchorElement, HtmlCanvasElement, HtmlImageElement, HtmlTextAreaElement,
    PointerEvent, Request, RequestCache, RequestInit, Response,
};
use yew::prelude::*;

const RING: &str = "#ff2d2d";

thread_local! {
    /// When this page loaded, epoch milliseconds: added to every data URL.
    static LOADED_MS: u64 = js_sys::Date::now() as u64;
}

/// `url?v=<revision>&ts=<epoch-ms>`. A file keeps its name across revisions
/// (`ibm2741.glb`), so a browser or proxy cache could show an older model or
/// photo; the revision and the page-load time make each URL new. (The local
/// server also sends no-cache headers, spot/web/Trunk.toml.)
fn fresh(url: &str, revision: &str) -> String {
    let ts = LOADED_MS.with(|t| *t);
    format!("{url}?v={revision}&ts={ts}")
}

// The interactive model view (viewer.js, three.js).
#[wasm_bindgen(module = "/viewer.js")]
extern "C" {
    fn show(canvas: &HtmlCanvasElement, url: &str, view: &str, width: u32, height: u32, ready: &js_sys::Function);
    fn reset();
}

async fn load_manifest() -> Result<Manifest, String> {
    let window = web_sys::window().ok_or("no window")?;
    let init = RequestInit::new();
    init.set_cache(RequestCache::NoStore);
    let request = Request::new_with_str_and_init(&fresh("data/manifest.json", "0"), &init).map_err(js)?;
    let response: Response = JsFuture::from(window.fetch_with_request(&request)).await.map_err(js)?.unchecked_into();
    if !response.ok() {
        return Err(format!("data/manifest.json: HTTP {} (run just spot-render)", response.status()));
    }
    let text = JsFuture::from(response.text().map_err(js)?).await.map_err(js)?;
    serde_json::from_str(&text.as_string().unwrap_or_default()).map_err(|e| format!("data/manifest.json: {e}"))
}

fn js(e: JsValue) -> String {
    e.as_string().unwrap_or_else(|| format!("{e:?}"))
}

fn now() -> Stamp {
    let d = js_sys::Date::new_0();
    Stamp {
        year: d.get_full_year(),
        month: d.get_month() + 1,
        day: d.get_date(),
        hour: d.get_hours(),
        minute: d.get_minutes(),
        second: d.get_seconds(),
    }
}

/// `?model=029&photo=lcm`, so a link opens a given photo.
fn step_from_url(manifest: &Manifest) -> Option<Step> {
    let search = web_sys::window()?.location().search().ok()?;
    let params = web_sys::UrlSearchParams::new_with_str(&search).ok()?;
    manifest.find(&params.get("model")?, params.get("photo").as_deref())
}

fn step_to_url(manifest: &Manifest, step: Step) {
    let (Some(window), Some((model, comparison))) = (web_sys::window(), manifest.get(step)) else { return };
    if let Ok(history) = window.history() {
        let url = format!("?model={}&photo={}", model.id, comparison.id);
        let _ = history.replace_state_with_url(&JsValue::NULL, "", Some(&url));
    }
}

/// A build time (ISO 8601, UTC) in the viewer's local time, to the second,
/// and as milliseconds for ordering two revisions.
fn built(iso: &str) -> Option<(String, f64)> {
    let d = js_sys::Date::new(&JsValue::from_str(iso));
    let ms = d.get_time();
    (!ms.is_nan()).then(|| {
        (format!("{:04}-{:02}-{:02} {:02}:{:02}:{:02}", d.get_full_year(), d.get_month() + 1, d.get_date(),
            d.get_hours(), d.get_minutes(), d.get_seconds()), ms)
    })
}

/// The label above a 3D view: which revision and when it was built. `class`
/// colors it: "newer" (green) when it is the later of the two shown, "older"
/// (amber) when the earlier, "same" (gray) when both views show one revision.
fn version_label(which: &str, sha: &str, iso: &str, class: &str) -> Html {
    let when = built(iso).map(|(text, _)| text).unwrap_or_else(|| "build time unknown".into());
    html! { <div class={classes!("version", class.to_string())}><b>{ which }</b>{ format!(" · built {when} · rev {sha}") }</div> }
}

fn save(href: &str, name: &str) -> Result<(), String> {
    let document = web_sys::window().and_then(|w| w.document()).ok_or("no document")?;
    let a: HtmlAnchorElement = document.create_element("a").map_err(js)?.unchecked_into();
    a.set_href(href);
    a.set_download(name);
    a.click();
    Ok(())
}

/// Keep a panel exactly the photo's shape: as wide as it may be, but no
/// taller than the window allows. Photo and model panels match, so a circle
/// lands where it was drawn and the 3D view is never stretched.
fn fit(width: u32, height: u32) -> String {
    format!("aspect-ratio:{width}/{height};max-width:calc((100dvh - 290px) * {width} / {height})")
}

#[derive(Properties, PartialEq)]
struct ModelViewProps {
    glb: String,
    /// The still render from the same camera, shown until the GLB is up.
    poster: String,
    name: String,
    /// The matched camera, JSON.
    view: String,
    width: u32,
    height: u32,
}

/// Our model in three.js (viewer.js), opening at the photo's camera. The GLB
/// and poster URLs come from [`fresh`].
#[function_component]
fn ModelView(p: &ModelViewProps) -> Html {
    let canvas_ref = use_node_ref();
    // None while the model loads; Some("") once shown; Some(error) if not.
    let state = use_state(|| None::<String>);
    {
        let (canvas_ref, state) = (canvas_ref.clone(), state.clone());
        let (glb, view, w, h) = (p.glb.clone(), p.view.clone(), p.width, p.height);
        use_effect_with((glb.clone(), view.clone()), move |_| {
            if let Some(canvas) = canvas_ref.cast::<HtmlCanvasElement>() {
                state.set(None);
                let done = Closure::once_into_js(move |error: String| state.set(Some(error)));
                show(&canvas, &glb, &view, w, h, done.unchecked_ref());
            }
        });
    }
    let ready = state.as_ref().is_some_and(|e| e.is_empty());
    html! {
        // The still render shows only until the model is up (the canvas is clear).
        <div class="model" style={format!("{}{}", fit(p.width, p.height),
            if ready { String::new() } else { format!(";background-image:url({})", p.poster) })}>
            <canvas ref={canvas_ref} class={classes!(ready.then_some("ready"))}
                aria-label={format!("Our model of the {}, interactive", p.name)} />
            if state.is_none() { <span class="loading-model">{ "Loading the 3D model…" }</span> }
            if let Some(e) = state.as_ref().filter(|e| !e.is_empty()) {
                <span class="loading-model">{ format!("Could not load the 3D model ({e}); showing the still render.") }</span>
            }
        </div>
    }
}

#[function_component]
fn App() -> Html {
    let manifest = use_state(|| None::<Rc<Manifest>>);
    let error = use_state(|| None::<String>);
    let step = use_state(|| Step { model: 0, comparison: 0 });
    let circle = use_state(|| None::<Circle>);
    let dragging = use_state(|| false);
    let saved = use_state(|| None::<String>);
    let note = use_state(String::new);
    let photo_ref = use_node_ref();

    {
        let (manifest, error, step) = (manifest.clone(), error.clone(), step.clone());
        use_effect_with((), move |_| {
            wasm_bindgen_futures::spawn_local(async move {
                match load_manifest().await {
                    Ok(m) if m.steps().is_empty() => error.set(Some("The manifest lists no comparisons.".into())),
                    Ok(m) => {
                        step.set(step_from_url(&m).unwrap_or(m.steps()[0]));
                        manifest.set(Some(Rc::new(m)));
                    }
                    Err(e) => error.set(Some(e)),
                }
            });
        });
    }

    let Some(m) = (*manifest).clone() else {
        return html! {
            <main class="loading">{ error.as_ref().map(|e| format!("Could not load the comparisons: {e}")).unwrap_or_else(|| "Loading…".into()) }</main>
        };
    };
    let steps = m.steps();
    let here = place(&steps, *step).unwrap_or(place(&steps, steps[0]).unwrap());
    let (model, comparison) = m.get(*step).unwrap_or(m.get(steps[0]).unwrap());
    let (w, h) = (comparison.width, comparison.height);
    let min_r = Circle::min_radius(w, h);

    let go = {
        let (m, step, circle, saved, note) = (m.clone(), step.clone(), circle.clone(), saved.clone(), note.clone());
        move |to: Option<Step>| {
            let (m, step, circle, saved, note) = (m.clone(), step.clone(), circle.clone(), saved.clone(), note.clone());
            Callback::from(move |_: MouseEvent| {
                if let Some(to) = to {
                    step.set(to);
                    circle.set(None);
                    saved.set(None);
                    note.set(String::new());
                    step_to_url(&m, to);
                }
            })
        }
    };

    // Pointer position in the shown photo's pixels.
    let to_photo = {
        let photo_ref = photo_ref.clone();
        move |e: &PointerEvent| -> Option<(f64, f64)> {
            let rect = photo_ref.cast::<HtmlImageElement>()?.get_bounding_client_rect();
            if rect.width() <= 0.0 || rect.height() <= 0.0 {
                return None;
            }
            let x = (e.client_x() as f64 - rect.left()) * w as f64 / rect.width();
            let y = (e.client_y() as f64 - rect.top()) * h as f64 / rect.height();
            Some((x.clamp(0.0, w as f64), y.clamp(0.0, h as f64)))
        }
    };
    let on_down = {
        let (circle, dragging, saved, note, to_photo) =
            (circle.clone(), dragging.clone(), saved.clone(), note.clone(), to_photo.clone());
        Callback::from(move |e: PointerEvent| {
            if e.button() != 0 {
                return;
            }
            e.prevent_default();
            if let Some(target) = e.target().and_then(|t| t.dyn_into::<web_sys::Element>().ok()) {
                let _ = target.set_pointer_capture(e.pointer_id());
            }
            if let Some((x, y)) = to_photo(&e) {
                // A circle after a download is a new difference: a new note.
                if saved.is_some() {
                    note.set(String::new());
                }
                circle.set(Some(Circle::start(x, y, min_r)));
                dragging.set(true);
                saved.set(None);
            }
        })
    };
    let on_move = {
        let (circle, dragging, to_photo) = (circle.clone(), dragging.clone(), to_photo.clone());
        Callback::from(move |e: PointerEvent| {
            if let (true, Some(c), Some((x, y))) = (*dragging, *circle, to_photo(&e)) {
                circle.set(Some(c.drag_to(x, y, min_r)));
            }
        })
    };
    let on_up = {
        let dragging = dragging.clone();
        Callback::from(move |_: PointerEvent| dragging.set(false))
    };
    let on_clear = {
        let (circle, saved, note) = (circle.clone(), saved.clone(), note.clone());
        Callback::from(move |_: MouseEvent| {
            circle.set(None);
            saved.set(None);
            note.set(String::new());
        })
    };
    let on_note = {
        let note = note.clone();
        Callback::from(move |e: InputEvent| {
            if let Some(area) = e.target().and_then(|t| t.dyn_into::<HtmlTextAreaElement>().ok()) {
                note.set(area.value());
            }
        })
    };
    let on_download = {
        let (circle, saved, error, note) = (circle.clone(), saved.clone(), error.clone(), note.clone());
        let (model, comparison) = (model.clone(), comparison.clone());
        Callback::from(move |_: MouseEvent| {
            let Some(c) = *circle else { return };
            let stamp = now();
            let stem = stamp.file_stem();
            let text = report(&model, &comparison, c, stamp, &note);
            let uri = format!("data:text/plain;charset=utf-8,{}", js_sys::encode_uri_component(&text));
            let result = save(&uri, &format!("{stem}.txt"));
            match result {
                Ok(()) => saved.set(Some(stem)),
                Err(e) => error.set(Some(e)),
            }
        })
    };

    let stroke = Circle::stroke(w, h);
    let ring = move |circle: Option<Circle>| circle.map(|c| {
        html! {
            <>
                <circle cx={c.x.to_string()} cy={c.y.to_string()} r={c.r.to_string()} fill="none"
                    stroke="rgba(0,0,0,.55)" stroke-width={(stroke + 2.0).to_string()} />
                <circle cx={c.x.to_string()} cy={c.y.to_string()} r={c.r.to_string()} fill="none"
                    stroke={RING} stroke-width={stroke.to_string()} />
            </>
        }
    });
    let photo_count = model.comparisons.len();
    // Which 3D view is newer, for the version labels' colors.
    let (latest_class, prior_class) = match (&model.before_sha256, &model.before_generated_utc) {
        (Some(b), _) if *b == model.glb_sha256 => ("same", "same"),
        (Some(_), Some(iso)) => match (built(&model.glb_generated_utc), built(iso)) {
            (Some((_, new)), Some((_, old))) if new > old => ("newer", "older"),
            (Some((_, new)), Some((_, old))) if new < old => ("older", "newer"),
            _ => ("same", "same"),
        },
        _ => ("same", "same"),
    };
    let status = match (&*saved, &*error) {
        (_, Some(e)) => format!("Error: {e}"),
        (Some(stem), _) => format!("Downloaded {stem}.txt."),
        (None, _) if circle.is_some() => "Describe the difference, drag again to resize, or press elsewhere to start over; then Download.".into(),
        _ => "Press on the photo where the model differs, and drag to size the circle.".into(),
    };

    html! {
        <>
        <main>
            <header>
                <h1>{ "Spot the differences" }</h1>
                <p class="where">
                    <b>{ &model.name }</b>
                    { format!(" · photo {} of {} · model {} of {} · {} of {} in all",
                        step.comparison + 1, photo_count, step.model + 1, m.models.len(), here.index + 1, here.count) }
                </p>
            </header>
            <nav>
                <button onclick={go(here.prev)} disabled={here.prev.is_none()}>{ "◀ Prev" }</button>
                <button onclick={go(here.next)} disabled={here.next.is_none()}>{ "Next ▶" }</button>
                <span class="gap"></span>
                <button onclick={on_clear} disabled={circle.is_none()}>{ "Clear circle" }</button>
                <button class="primary" onclick={on_download} disabled={circle.is_none()}>{ "Download" }</button>
            </nav>
            <label class="note">
                <span class="label">
                    <b>{ "What's different?" }</b>
                    <small>{ "Say what is wrong and how it should be: color, shape, size, spacing, angle, gap, position, \
                        texture, lettering, or a part that is missing or extra." }</small>
                </span>
                <textarea rows="2" value={(*note).clone()} oninput={on_note}
                    placeholder="e.g. the pins should be straight, not bent, and closer to the corner" />
            </label>
            <p class="status" role="status">{ status }</p>
            <section class={classes!("pair", comparison.before.is_some().then_some("three"))}>
                <figure>
                    <figcaption>{ "Photo: circle what the model lacks or gets wrong" }</figcaption>
                    <div class="photo" style={fit(w, h)} onpointerdown={on_down} onpointermove={on_move}
                        onpointerup={on_up.clone()} onpointercancel={on_up}>
                        <img ref={photo_ref} src={fresh(&comparison.photo, &comparison.photo_sha256)} width={w.to_string()} height={h.to_string()}
                            alt={format!("Photo of the {}", model.name)} draggable="false" />
                        <svg viewBox={format!("0 0 {w} {h}")} preserveAspectRatio="none" aria-hidden="true">{ for ring(*circle) }</svg>
                    </div>
                    { credit(comparison) }
                </figure>
                <figure>
                    <figcaption>
                        { if comparison.before.is_some() { "Latest model, with fixes: drag to orbit, right-drag to pan, wheel to zoom " }
                          else { "Our model, from a matching camera: drag to orbit, right-drag to pan, wheel to zoom " } }
                        <button class="small" onclick={Callback::from(|_: MouseEvent| reset())}>{ "Reset views" }</button>
                    </figcaption>
                    { version_label("Latest", &model.glb_sha256, &model.glb_generated_utc, latest_class) }
                    <div class="latest">
                        <ModelView glb={fresh(&model.glb, &model.glb_sha256)} poster={fresh(&comparison.model, &model.glb_sha256)} name={model.name.clone()}
                            view={serde_json::to_string(&comparison.view).unwrap_or_default()} width={w} height={h} />
                        <svg viewBox={format!("0 0 {w} {h}")} preserveAspectRatio="none" aria-hidden="true" style={fit(w, h)}>{ for ring(*circle) }</svg>
                    </div>
                </figure>
                if let (Some(before), Some(sha)) = (&comparison.before, &model.before_sha256) {
                    <figure>
                        <figcaption>{ "Prior model: the version you gave feedback on (moves with the latest)" }</figcaption>
                        { version_label("Prior", sha, model.before_generated_utc.as_deref().unwrap_or_default(), prior_class) }
                        <div class="latest">
                            <ModelView glb={fresh(model.before_glb.as_deref().unwrap_or_default(), sha)} poster={fresh(before, sha)}
                                name={format!("{} (prior)", model.name)}
                                view={serde_json::to_string(&comparison.view).unwrap_or_default()} width={w} height={h} />
                            <svg viewBox={format!("0 0 {w} {h}")} preserveAspectRatio="none" aria-hidden="true" style={fit(w, h)}>{ for ring(*circle) }</svg>
                        </div>
                        <p class="credit">{ format!("Baseline {}: the models as they were when this round of feedback was written.",
                            model.baseline.as_deref().unwrap_or("?")) }</p>
                    </figure>
                }
            </section>
            // Below the comparison: the latest model path traced by Bob from the photo's
            // camera (scripts/spot_bob.py), a still the size of the photo, in the same grid
            // so it is as wide as the panels above. Absent when the view has none.
            if let Some(bob) = &comparison.bob {
                <section class={classes!("pair", "bob", comparison.before.is_some().then_some("three"))}>
                    <figure>
                        <figcaption>
                            { "Bob render" }
                            <small>{ " \u{00b7} Bob (Metal path tracer) render of the same model and camera" }
                                { comparison.bob_ms.map(|ms| format!(" \u{00b7} {:.1} s", ms / 1000.0)).unwrap_or_default() }</small>
                        </figcaption>
                        <div class="still" style={fit(w, h)}>
                            <img src={fresh(bob, &format!("{}-{}", model.glb_sha256, comparison.bob_ms.unwrap_or_default()))}
                                width={w.to_string()} height={h.to_string()} draggable="false"
                                alt={format!("Our model of the {}, rendered by Bob from the photo's camera", model.name)} />
                            <svg viewBox={format!("0 0 {w} {h}")} preserveAspectRatio="none" aria-hidden="true">{ for ring(*circle) }</svg>
                        </div>
                    </figure>
                </section>
            }
        </main>
        { footer() }
        </>
    }
}

const REPO: &str = "https://github.com/softwarewrighter/console-3D";

/// App and models are the repository's (MIT); each photo keeps its own
/// license, credited beside it and listed in full in the repository.
fn footer() -> Html {
    html! {
        <footer>
            <span>{ "App and models: Copyright (c) 2026 Michael A. Wright, " }
                <a href={format!("{REPO}/blob/main/LICENSE")}>{ "MIT License" }</a></span>
            <span class="sep">{ "\u{00b7}" }</span>
            <span>{ "Photos: each under its own license, credited beside it \u{2014} " }
                <a href={format!("{REPO}/blob/main/references/licensed/README.md")}>{ "all photo credits and licenses" }</a></span>
            <span class="sep">{ "\u{00b7}" }</span>
            <a href={REPO.to_string()}>{ "GitHub" }</a>
        </footer>
    }
}

fn main() {
    yew::Renderer::<App>::new().render();
}

/// The photo credit. A licensed photo names its title, author, license and
/// Commons file page, and what we changed: what CC BY and BY-SA ask for.
fn credit(comparison: &spot_core::Comparison) -> Html {
    match &comparison.attribution {
        Some(a) => html! {
            <p class="credit">
                { "Photo: \u{201c}" }<a href={a.file_page.clone()} target="_blank" rel="noopener">{ a.title.clone() }</a>
                { format!("\u{201d} by {}, licensed under ", a.author) }
                <a href={a.license_url.clone()} target="_blank" rel="license noopener">{ a.license.clone() }</a>
                { format!(", via {}. ", a.via) }
                { format!("Changes: {}.", a.changes) }
                if a.share_alike { { " This adapted photo is shared under the same license." } }
            </p>
        },
        None => html! {
            <p class="credit">{ format!("Photo: {} \u{2014} license not established; local review only.", comparison.credit) }</p>
        },
    }
}

