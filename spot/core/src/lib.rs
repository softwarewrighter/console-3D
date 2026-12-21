//! Spot the differences: the logic shared by the browser (Yew) and desktop
//! (Tauri) apps. Nothing here touches a browser or a file system.
//!
//! The app shows one photo of real equipment beside our model rendered from a
//! matching camera. The user circles a detail the model lacks or gets wrong,
//! and the app saves the circled photo plus a text report with the same
//! timestamped name.

use serde::{Deserialize, Serialize};

/// `spot/web/data/manifest.json`, written by `scripts/spot_render.py`.
#[derive(Clone, Debug, PartialEq, Serialize, Deserialize)]
pub struct Manifest {
    pub generated_utc: String,
    pub models: Vec<Model>,
}

#[derive(Clone, Debug, PartialEq, Serialize, Deserialize)]
pub struct Model {
    pub id: String,
    pub name: String,
    /// First 12 hex digits of the GLB's SHA-256: which revision was rendered.
    pub glb_sha256: String,
    pub glb_generated_utc: String,
    /// The model itself, for the interactive viewer.
    pub glb: String,
    pub comparisons: Vec<Comparison>,
}

/// A camera matched to a photo, in glTF coordinates (Y up, the model's front
/// toward +Z): the viewer opens here and returns here on reset.
#[derive(Clone, Debug, PartialEq, Serialize, Deserialize)]
pub struct View {
    pub position: [f64; 3],
    /// The point the view orbits.
    pub target: [f64; 3],
    pub up: [f64; 3],
    /// Vertical field of view, degrees.
    pub fov: f64,
    /// Lens shift, as a fraction of the frame's longer side.
    pub shift: [f64; 2],
    /// Model parts the photo does not show, hidden in the view.
    #[serde(default)]
    pub hide: Vec<String>,
}

/// Who made a licensed photo, under which license, and what we changed:
/// what CC BY and CC BY-SA require wherever the photo is shown.
#[derive(Clone, Debug, PartialEq, Serialize, Deserialize)]
pub struct Attribution {
    /// The file's title on Wikimedia Commons.
    pub title: String,
    pub author: String,
    /// Short license name, such as `CC BY-SA 4.0`.
    pub license: String,
    pub license_url: String,
    /// The Commons file page: source, full license and history.
    pub file_page: String,
    /// What we changed, for the license's "indicate changes".
    pub changes: String,
    pub share_alike: bool,
    /// Where the photo is published: Wikimedia Commons, or this repository.
    #[serde(default = "commons")]
    pub via: String,
}

fn commons() -> String {
    "Wikimedia Commons".into()
}

#[derive(Clone, Debug, PartialEq, Serialize, Deserialize)]
pub struct Comparison {
    pub id: String,
    /// The photo the app shows and the user circles, relative to the app.
    pub photo: String,
    /// Our model rendered from the matching camera, the same size.
    pub model: String,
    pub width: u32,
    pub height: u32,
    /// The photo in the repository; the size and offset of the part shown
    /// (all of it unless the comparison crops it).
    pub source_photo: String,
    pub source_size: [u32; 2],
    #[serde(default)]
    pub source_offset: [u32; 2],
    /// The first 12 hex digits of the shown photo's SHA-256: which image the
    /// circle's pixels refer to.
    #[serde(default)]
    pub photo_sha256: String,
    /// The licensed photo's slug in references/licensed/photos.json.
    #[serde(default)]
    pub source_slug: String,
    pub credit: String,
    /// Present when the photo's license is established.
    #[serde(default)]
    pub attribution: Option<Attribution>,
    pub view: View,
}

/// One step through the comparisons: model index and comparison index.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub struct Step {
    pub model: usize,
    pub comparison: usize,
}

impl Manifest {
    /// Every comparison in order: a model's photos, then the next model's.
    pub fn steps(&self) -> Vec<Step> {
        self.models
            .iter()
            .enumerate()
            .flat_map(|(m, model)| (0..model.comparisons.len()).map(move |c| Step { model: m, comparison: c }))
            .collect()
    }

    pub fn get(&self, step: Step) -> Option<(&Model, &Comparison)> {
        let model = self.models.get(step.model)?;
        Some((model, model.comparisons.get(step.comparison)?))
    }

    /// The step for `model/comparison` ids (as in a link), if there is one.
    pub fn find(&self, model: &str, comparison: Option<&str>) -> Option<Step> {
        let m = self.models.iter().position(|x| x.id == model)?;
        let c = match comparison {
            Some(id) => self.models[m].comparisons.iter().position(|x| x.id == id)?,
            None => 0,
        };
        (c < self.models[m].comparisons.len()).then_some(Step { model: m, comparison: c })
    }
}

/// Position of `step` in [`Manifest::steps`], with the steps either side.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub struct Place {
    pub index: usize,
    pub count: usize,
    pub prev: Option<Step>,
    pub next: Option<Step>,
}

pub fn place(steps: &[Step], step: Step) -> Option<Place> {
    let index = steps.iter().position(|s| *s == step)?;
    Some(Place {
        index,
        count: steps.len(),
        prev: index.checked_sub(1).map(|i| steps[i]),
        next: steps.get(index + 1).copied(),
    })
}

/// A circle on the photo, in the shown photo's pixels.
#[derive(Clone, Copy, Debug, PartialEq)]
pub struct Circle {
    pub x: f64,
    pub y: f64,
    pub r: f64,
}

impl Circle {
    /// Smallest radius, in photo pixels, for a photo `width` x `height`: still
    /// plainly a circle, about 1.5% of the shorter side and never under 8 px.
    pub fn min_radius(width: u32, height: u32) -> f64 {
        (width.min(height) as f64 * 0.015).max(8.0)
    }

    /// The circle a press at `(x, y)` starts.
    pub fn start(x: f64, y: f64, min_r: f64) -> Circle {
        Circle { x, y, r: min_r }
    }

    /// The same circle, resized so its edge follows the pointer at `(x, y)`,
    /// never below `min_r`.
    pub fn drag_to(self, x: f64, y: f64, min_r: f64) -> Circle {
        Circle { r: ((x - self.x).hypot(y - self.y)).max(min_r), ..self }
    }

    /// Ring width that reads at any photo size.
    pub fn stroke(width: u32, height: u32) -> f64 {
        (width.max(height) as f64 / 350.0).max(2.5)
    }
}

/// Local time, for the file names and the report.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub struct Stamp {
    pub year: u32,
    pub month: u32,
    pub day: u32,
    pub hour: u32,
    pub minute: u32,
    pub second: u32,
}

impl Stamp {
    /// `20261220-153012`: sorts by time; the `.png` and `.txt` share it.
    pub fn file_stem(&self) -> String {
        format!(
            "{:04}{:02}{:02}-{:02}{:02}{:02}",
            self.year, self.month, self.day, self.hour, self.minute, self.second
        )
    }
}

/// The text report saved beside the circled photo: what was circled, on
/// which photo, against which model revision. `note` is the user's own
/// description, empty until the app asks for one.
pub fn report(model: &Model, comparison: &Comparison, circle: Circle, stamp: Stamp, note: &str) -> String {
    let scale_x = comparison.source_size[0] as f64 / comparison.width as f64;
    let scale_y = comparison.source_size[1] as f64 / comparison.height as f64;
    // A note of several lines keeps them, each indented under `note:`.
    let note = note.trim().lines().map(str::trim_end).collect::<Vec<_>>().join("\n  ");
    format!(
        "spot the differences\n\
         saved: {stem}\n\
         model: {id} ({name})\n\
         model glb sha256: {sha} (built {built})\n\
         photo id: {id}/{cid}\n\
         photo: {photo} ({w} x {h} px shown, sha256 {psha})\n\
         source photo: {source}{slug} ({sw} x {sh} px{offset})\n\
         credit: {credit}\n\
         {license}\
         circle center and radius (shown photo px): x {x:.0}, y {y:.0}, radius {r:.0}\n\
         circle center and radius (source photo px): x {ox:.0}, y {oy:.0}, radius {or:.0}\n\
         circle (fraction of width, height): x {fx:.4}, y {fy:.4}, radius {fr:.4}\n\
         note: {note}\n",
        stem = stamp.file_stem(),
        id = model.id,
        name = model.name,
        sha = model.glb_sha256,
        built = model.glb_generated_utc,
        cid = comparison.id,
        photo = comparison.photo,
        w = comparison.width,
        h = comparison.height,
        source = comparison.source_photo,
        psha = if comparison.photo_sha256.is_empty() { "unknown" } else { &comparison.photo_sha256 },
        slug = if comparison.source_slug.is_empty() { String::new() } else { format!(" [{}]", comparison.source_slug) },
        offset = match comparison.source_offset {
            [0, 0] => String::new(),
            [x, y] => format!(", cropped at {x}, {y}"),
        },
        sw = comparison.source_size[0],
        sh = comparison.source_size[1],
        credit = comparison.credit,
        license = match &comparison.attribution {
            Some(a) => format!("license: {} ({})\nphoto file page: {}\n", a.license, a.license_url, a.file_page),
            None => "license: not established (local review only)\n".to_string(),
        },
        x = circle.x,
        y = circle.y,
        r = circle.r,
        ox = comparison.source_offset[0] as f64 + circle.x * scale_x,
        oy = comparison.source_offset[1] as f64 + circle.y * scale_y,
        or = circle.r * scale_x,
        fx = circle.x / comparison.width as f64,
        fy = circle.y / comparison.height as f64,
        fr = circle.r / comparison.width as f64,
        note = if note.is_empty() { "(none)" } else { &note },
    )
}

#[cfg(test)]
mod tests {
    use super::*;

    fn comparison(id: &str) -> Comparison {
        Comparison {
            id: id.into(),
            photo: format!("data/m/{id}-photo.jpg"),
            model: format!("data/m/{id}-model.jpg"),
            width: 1400,
            height: 1050,
            source_photo: format!("references/{id}.jpg"),
            source_size: [2800, 2100],
            source_offset: [0, 0],
            photo_sha256: "0123456789ab".into(),
            source_slug: String::new(),
            credit: "test".into(),
            attribution: None,
            view: View { position: [0.0, 1.0, 2.0], target: [0.0; 3], up: [0.0, 1.0, 0.0], fov: 30.0, shift: [0.0; 2], hide: vec![] },
        }
    }

    fn manifest() -> Manifest {
        let model = |id: &str, n: usize| Model {
            id: id.into(),
            name: format!("Model {id}"),
            glb_sha256: "abc123".into(),
            glb_generated_utc: "2026-12-14".into(),
            glb: format!("data/{id}/{id}.glb"),
            comparisons: (0..n).map(|i| comparison(&format!("c{i}"))).collect(),
        };
        Manifest { generated_utc: "now".into(), models: vec![model("a", 2), model("b", 0), model("c", 1)] }
    }

    #[test]
    fn steps_run_through_each_models_photos_then_the_next_model() {
        let steps = manifest().steps();
        assert_eq!(
            steps,
            vec![
                Step { model: 0, comparison: 0 },
                Step { model: 0, comparison: 1 },
                Step { model: 2, comparison: 0 },
            ]
        );
    }

    #[test]
    fn prev_is_off_at_the_first_photo_and_next_at_the_last() {
        let steps = manifest().steps();
        let first = place(&steps, steps[0]).unwrap();
        assert_eq!((first.prev, first.next), (None, Some(steps[1])));
        let middle = place(&steps, steps[1]).unwrap();
        assert_eq!((middle.prev, middle.next), (Some(steps[0]), Some(steps[2])));
        let last = place(&steps, steps[2]).unwrap();
        assert_eq!((last.prev, last.next, last.index, last.count), (Some(steps[1]), None, 2, 3));
    }

    #[test]
    fn find_takes_model_and_optional_comparison_ids() {
        let m = manifest();
        assert_eq!(m.find("a", Some("c1")), Some(Step { model: 0, comparison: 1 }));
        assert_eq!(m.find("c", None), Some(Step { model: 2, comparison: 0 }));
        assert_eq!(m.find("b", None), None);
        assert_eq!(m.find("a", Some("nope")), None);
    }

    #[test]
    fn a_circle_starts_at_the_minimum_and_follows_the_pointer_but_never_below_it() {
        let min = Circle::min_radius(1400, 1050);
        assert!((min - 15.75).abs() < 1e-9);
        assert_eq!(Circle::min_radius(300, 200), 8.0);
        let c = Circle::start(100.0, 100.0, min);
        assert_eq!(c.r, min);
        assert_eq!(c.drag_to(130.0, 140.0, min).r, 50.0);
        assert_eq!(c.drag_to(101.0, 100.0, min).r, min);
        assert_eq!(c.drag_to(130.0, 140.0, min).drag_to(105.0, 100.0, min).r, min);
    }

    #[test]
    fn the_file_stem_sorts_by_time() {
        let s = Stamp { year: 2026, month: 12, day: 5, hour: 9, minute: 3, second: 7 };
        assert_eq!(s.file_stem(), "20261205-090307");
    }

    #[test]
    fn the_report_names_the_model_revision_photo_and_circle_in_both_scales() {
        let m = manifest();
        let (model, comparison) = m.get(Step { model: 0, comparison: 1 }).unwrap();
        let stamp = Stamp { year: 2026, month: 12, day: 20, hour: 15, minute: 30, second: 12 };
        let text = report(model, comparison, Circle { x: 700.0, y: 525.0, r: 40.0 }, stamp, "");
        assert!(text.contains("saved: 20261220-153012\n"));
        assert!(text.contains("model: a (Model a)\n"));
        assert!(text.contains("model glb sha256: abc123"));
        assert!(text.contains("photo id: a/c1\n"));
        assert!(text.contains("circle center and radius (shown photo px): x 700, y 525, radius 40\n"));
        assert!(text.contains("circle center and radius (source photo px): x 1400, y 1050, radius 80\n"));
        assert!(text.contains("x 0.5000, y 0.5000, radius 0.0286"));
        assert!(text.ends_with("note: (none)\n"));
        let noted = report(model, comparison, Circle { x: 1.0, y: 1.0, r: 9.0 }, stamp, "  knob is round, not square \n");
        assert!(noted.ends_with("note: knob is round, not square\n"));
        let lines = report(model, comparison, Circle { x: 1.0, y: 1.0, r: 9.0 }, stamp, "pins bent\r\ncloser to the corner\n");
        assert!(lines.ends_with("note: pins bent\n  closer to the corner\n"));
        assert!(text.contains("license: not established (local review only)\n"));
    }

    #[test]
    fn a_licensed_cropped_photo_reports_its_license_and_the_circle_in_the_whole_photo() {
        let mut c = comparison("c");
        c.source_offset = [1000, 500];
        c.attribution = Some(Attribution {
            title: "IBM 3279-S3G.jpg".into(),
            author: "Patrick Finnegan".into(),
            license: "CC BY 2.0".into(),
            license_url: "https://creativecommons.org/licenses/by/2.0".into(),
            file_page: "https://commons.wikimedia.org/wiki/File:IBM_3279-S3G.jpg".into(),
            changes: "cropped".into(),
            share_alike: false,
            via: commons(),
        });
        let m = Manifest { models: vec![Model { comparisons: vec![c], ..manifest().models[0].clone() }], ..manifest() };
        let (model, comparison) = m.get(Step { model: 0, comparison: 0 }).unwrap();
        let stamp = Stamp { year: 2026, month: 12, day: 20, hour: 15, minute: 30, second: 12 };
        let text = report(model, comparison, Circle { x: 700.0, y: 525.0, r: 40.0 }, stamp, "");
        assert!(text.contains("license: CC BY 2.0 (https://creativecommons.org/licenses/by/2.0)\n"));
        assert!(text.contains("photo file page: https://commons.wikimedia.org/wiki/File:IBM_3279-S3G.jpg\n"));
        assert!(text.contains("circle center and radius (source photo px): x 2400, y 1550, radius 80\n"));
    }

    #[test]
    fn the_manifest_reads_what_spot_render_writes() {
        let json = r#"{"generated_utc":"2026-12-20T15:00:00+00:00","models":[{"id":"2741","name":"IBM 2741 APL terminal",
            "glb_sha256":"bb93b6f8607a","glb_generated_utc":"2026-12-14","glb":"data/2741/ibm2741.glb","comparisons":[{"id":"front",
            "photo":"data/2741/front-photo.jpg","model":"data/2741/front-model.jpg","width":1400,"height":1050,
            "source_photo":"references/ibm2741-terminal.jpg","source_size":[3264,2448],"credit":"CC BY-SA 4.0",
            "view":{"position":[0,0.69,0.64],"target":[0,0.11,0],"up":[0,0.74,-0.67],"fov":33.4,"shift":[0,-0.067]}}]}]}"#;
        let m: Manifest = serde_json::from_str(json).unwrap();
        assert_eq!(m.steps().len(), 1);
        assert_eq!(m.models[0].comparisons[0].source_size, [3264, 2448]);
    }
}
