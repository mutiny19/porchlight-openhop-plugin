# Porchlight's interface: what it shows, and what must carry forward

The page the porch's owner sees was rebuilt in 0.15.0. This file is the running record of what that page is for and
what it must keep, so a change to the interface never drops a setting, a rule or a decision. Update it with every
change of direction. What Porchlight does on the mesh is in the [README](../README.md); every message it can send is in
[MESSAGES.md](MESSAGES.md).

## The principle

**One view: the map.** It is three things at once:

1. **A view of what the porch is doing and what it hears**: channel traffic, who it answered, what it stayed quiet
   for, which other porches were heard.
2. **The control and decision point**: every setting lives where its effect is seen.
3. **A loop**: a decision changes the view straight away (the answer it would give, the repeaters in reach, the
   counts), so the owner sees what a setting does before trusting it.

It is the only interface. Nothing may exist only in a hidden page, a dialog or a log file.

## Who it is for

**The owner of an openHop repeater who installed the Porchlight plugin.** The plugin serves the local mesh, and what
it does there is documented in the README. This interface is that owner's view of their plugin: what it hears, what it
is doing on the mesh, and the controls to steer it. It is not a public map with owner features added. Design for the
owner first; anything for people without the owner's sign-in is an optional extra, later.

## Design decisions made so far

| Decision | Why |
|---|---|
| Amber means this porch, lit. Talk is a pale glow. | One meaning per colour. |
| The glow shows where posts **start**, not every repeater that relayed them | Counted along routes, the hub beside this repeater carried 534 of a week's 592 posts and always looked busiest. |
| This repeater is the only house. Unlit, it has no lamp and no glow. Other porches are listed in the panel, never drawn. | A dark porch isn't a porch on the map. Another porch's posts name its area, not its place: a mark at the repeater that passed them on said "a porch is here" where there was none. |
| A porch is known only by the area it names and the repeater its posts come in through | Every install is called "Porchlight"; there is no other identity on air. |
| Channel colours: the four busiest get sky, green, pink, violet from their name; the rest are chalk | Cool colours only (warm is for porches); the same colour on every device; colour is never the only cue. |
| No message text and no names of people outside the owner's signed-in view | Counts only; senders are "senders" (many are apps), bucketed. |
| Bots and porches are left out of counts, and said so | Honest numbers. |
| One sheet pattern for everything opened (channel, repeater, porch, settings) | One way in, one way out. |
| One type, space and corner scale; one icon set | Two style systems stacked was what looked sloppy. |
| Search, timeline and view options are tucked away; the list and the map are what shows | Calm by default. |
| The header is one row: the porch light's switch, the name, Music, Settings; one line of status under it | The porch light is the header, not an extra row; one Settings button. |
| Controls must look like controls: a switch, a labelled button | The owner three times didn't see an icon or a line of text as the way in. |
| Works without the map's background tiles | The list and controls must not depend on the internet. |

## On-air behaviour: every rule, its setting, and where the interface shows it

These are the behaviours accepted in the openHop catalogue reviews (PRs #58, #81, #89). None may change by
accident in a redesign.

| Behaviour on the mesh | Setting (default) | Owner control | What the view shows |
|---|---|---|---|
| Speaks only in `#porchlight`; never DMs, never another channel | fixed | none | stated in the porch sheet |
| Answers only explicit requests: a knock, `help`, `#names`, `porchlight regions`, `porchlight region <name>`, a part again | fixed | none | the ledger: requests heard by kind |
| Answers only people within N hops | `max_reply_hops` (4; 0, 2, 4, 6, 8) | Brightness | repeaters and porches within reach; requests left unanswered as "too far" |
| One porch answers, usually the nearest; others stay quiet; if two start together one stops; porches never answer each other | fixed (after quiet air: `reply_base_seconds` 2 + `reply_hop_seconds` 6 per hop + 0 to `reply_random_steps` 3 more such steps) | none | ledger: answered by this porch / by a nearer porch |
| An answer takes at most N posts | `max_parts_per_answer` (3; 1 to 4) | Posts per answer | the answer preview, split into its posts |
| What a knock gets: welcome (first time), then busiest channels, new channels, regions | `area`, `top_count` (4; 3 to 10), `top_hours` (168), `newest_days` (3), `newest_count` (4) | Area, how many, counted over | the exact text it would send now |
| One person: at most 3 answers in 10 minutes, 6 an hour | `person_per_10min`, `person_per_hour` | none (not on the page by design) | ledger: "had their share" |
| All posts together: at most 30 an hour, counted across restarts | `max_posts_per_hour` (30) | none | posts used this hour; ledger: "hourly limit" |
| Holds back on a busy mesh: 12+ packets heard in a minute; answers take at most 2 posts; a post with no quiet moment in 90 s is dropped | `busy_heard_per_min` (12), `busy_max_parts` (2), `busy_wait_s` (90) | none | "holding back" on the house; ledger: "dropped, mesh busy" |
| No resends: a lost post is not sent again; the asker can ask for a part | fixed | none | stated |
| Announcements of channels new here: off by default | `announce` (false), `announce_per_hour` (2; 1 to 4), `announce_per_day` (6; 1 to 12), `quiet_days` (7) | Announce, pace | what would be announced; used today |
| Region scope: empty by default; needs Repeater 1.1.5; an invalid or unusable scope stops all posts; names follow MeshCore's `is_name_char` subset | `region_scope` ("") | Region scope | "sending nothing" on the house with the reason |
| Bots are never answered; spotted bots' posts still count but mark a channel "(bots)" at half or more | `detect_bots` (true), `ignore_names` ([]), `auto_channels` (["#wardriving"]) | Leave bots out, Bot names, mark a channel automated | bots spotted with why; channels marked; counts change |
| A sender that fires at Porchlight's posts within seconds, twice in an hour, isn't answered for a day | fixed | none | bots spotted: "fired at our posts" |
| A visitor is welcomed once (by any porch) | `greet_days` (180) | none | the preview shows both the welcome and the later answer |
| Only one porch plugin lit on a repeater at a time | fixed | none | "another porch plugin holds the light" |

## Channels and names

| What | Setting | Where |
|---|---|---|
| Names the owner teaches it | `hashtags` | Names and keys: add only |
| Private channels (name and 32-hex key) | `private` | Names and keys: add; a key can be taken off again (it is the owner's secret) |
| Name sources (the shared names list; others the owner adds) | `name_sources` | Names and keys: see each one's count and when it was fetched; add by address |
| Finding names by itself; more names to try | `discovery` (true), `guesses` | not on the page (see below) |
| Names people send in over the mesh (`#name` in `#porchlight`) | none | shown where they arrive; stay on the porches that hear them |
| Channels heard without a key | none | "Heard, can't read": add its name or key |
| The last 100 messages of each channel it can read | `per_channel` (100) | the channel's sheet, owner only |

**Names are only ever added.** A name is only something to try: a channel shows up on a porch, and counts as new
there, only when that porch decodes a real message on it. Sharing a name shares nothing else. So the interface never
offers to remove a name or a source of names, or to turn name finding off: each would only make the porch blind to
channels, which is the opposite of what it is for. (The owner asked: "why would anyone want to remove a name or name
source?") The settings still exist in the plugin's configuration.

Decisions already made about names: no CoreScope source in the plugin (the daily Names workflow on GitHub queries
them; porches read only the published list); the name-list expansion plan was cancelled (leave the list as it is);
what's local stays local.

## The owner's access

| What | Where |
|---|---|
| Connect: makes Porchlight's own openHop API token with the owner's sign-in; never pasted | on the house when not connected |
| Token refused: Connect again | on the house |
| Sign-in ran out | on the house, with the way back to openHop |
| Light the porch, Turn off | the house, the porch sheet, the header |
| Remove (turns off, removes the companion and the token; before uninstalling) | the porch sheet, with a confirm |
| Update (GitHub installs only; the catalogue updates its own installs) | What's new |
| Version and release notes | Settings, What's new, the foot of the list |

## How it is built (0.15.0)

One page, served by openHop at `/plugins/<id>/`, exactly as Porchlight's page is. No port is opened and no database
is read.

- **From openHop, with the dashboard's sign-in:** the repeaters and where they are (`/api/adverts_by_contact_type`),
  this repeater (`/api/stats`), live packets and the last day for the replay (`/api/filtered_packets`), settings
  and the plugin's data (`/api/plugins/settings`, `/api/plugins/runtime`). openHop already has these; the page asks
  openHop.
- **From the plugin (`runtime.json`):** what it has always written (channels with their last 100 messages, the porch,
  regions, names, the update), plus one small index for the map (`porchlight/mapindex.py`): the newest 100 posts of
  each hashtag channel, with when, which channel, a number for the sender, bot or not, and the repeaters it came
  through, and a count per channel per hour for four weeks. No text, no names. It is built from the packets the
  watcher already fetches, plus one read of about a month of channel packets at start and whenever a channel's name
  is found.
- **Worked out in the page** (the `<map-math>` block, tested in node): where posts start, routes, reach, the pulse per
  hour, repeaters within the porch's reach, porches heard.
- **Off-grid:** everything above works with no internet. Only the map's background (land, water, roads, town names,
  from OpenFreeMap) needs it; without it the repeaters, the glow and live messages are drawn on a plain background,
  and the foot of the list says so. The map library is shipped with the page.
- **Colours and type** follow the openHop dashboard (its surfaces, text, borders, blue for links, its type stack), so
  the page reads as part of it. Amber stays the porch light.
- **What the page leads with** is what the porch is doing for the mesh: whether it is answering, what was asked and
  said in `#porchlight` today, how many channels it reads and names it tries. The map is the picture of that.

- **The owner is aware and in control.** What the porch does shows as it happens: a knock and its answer as a large
  card and on the map; what another porch teaches, drawn from where it was heard; smaller things (a name found, a bot
  spotted, a busy mesh, names fetched) as notes that fade, with the last few kept under "Just now". All of it is
  worked out in the page by comparing what the plugin reports from one moment to the next; nothing is added to the
  porch's own code. The light switch stays in the header whatever is open.

## Regions, true to MeshCore and openHop

Read from the MeshCore firmware and openHop's source (2026-12-18):

- A region scope is a 2-byte code in the packet header (`ROUTE_TYPE_TRANSPORT_FLOOD`), worked out from the region's key
  and the packet. A public region's key comes from its name.
- **Hearing is not filtered.** MeshCore end nodes don't check the code on receive, and openHop passes every channel
  message to its companions and logs every packet. Porchlight reads scoped messages whatever regions are carried here.
- **Relaying is.** A repeater forwards a scoped flood only for a region it carries (openHop: its transport keys, each
  allow or deny). So scoped traffic reaches a repeater directly, or through repeaters that carry its region.
- So: **carrying a region is openHop's setting and the repeater owner's decision.** Porchlight never writes it.
  Porchlight listens (names the scoped traffic it hears), learns region names (from people in `#porchlight`, from other
  porches, from the owner, and from what openHop's neighbors say they carry), and can keep its own posts inside one
  region (the porch's Region scope, sent as the scope of each post).
- A region suggested on air is a name to try, nothing more. The owner sees it under "learned, not carried here" and
  decides in openHop whether to carry it.
- **The porch's own scope** is chosen from the regions openHop carries with flood allowed, none by default, with what
  openHop knows about its reach shown beside it. The porch's scope applies to all its posts, as released.
  **Decided against (owner, 2026-12-19):** answering in the scope a request came in. The porch does not change its
  scope per request.
- No guessing of region names from the big list of channel names: the code is 16 bits, so a list of 169,000 names
  would fit about 2.6 names to every packet by chance.

## Decisions taken along the way

- **No map without sign-in.** The page is for the owner, signed in to openHop. Nothing is served on another port.
- **Porches shown are porches heard on air.** There is no list of porches fetched from anywhere. They are listed by the
  area they name, for 7 days, and never placed on the map: nothing on air says where they are (0.15.4).
- **The map's background can be switched off** (Settings, Look and sound), so the page asks nothing of any outside
  server. It is on by default, as on openHop's own maps.
- **Lit, there is no "Light the porch" button** in the porch's sheet; Save leads. Turn off is always there.
- **Region scopes** show as the porch already counts them (names and how often); they are not placed on the map.

- **The credit and license notice** sit at the foot of Settings, in small text, as `NOTICE` asks.

- **Settings say what they do (0.15.6, owner: "simpler to use, and more clear on what each setting does").** The porch's
  ten settings keep their names, choices, behaviour and full explanations (the reviewed words); each gained one plain
  line in view, the explanation moved from an "i" to "More", and they are grouped under four headings. Save and Turn
  off are in a bar that stays in view; Remove is alone at the end. Channels and keys names its parts by what the owner
  wants to do and explains the kinds of name list. Names and sources are still add-only.
- **A CoreScope is not a setting.** Owners asked how to add one. Porches never contact a CoreScope: the daily Names job
  reads the ones in `tools/corescopes.json` for every porch. The page says so and links to GitHub to suggest one.

- **Sign-in (0.15.6).** The owner asked whether Porchlight could have its own sign-in for openHop. It does not take the
  password: a plugin page asking for the dashboard password is a question for the openHop team first. Instead the page
  keeps the sign-in alive in a background tab, and a lapsed one is a button that opens openHop in a new tab; the page
  resumes by itself.

## Open questions

- **A phone.** Narrow screens (760 px and under) get a bottom sheet. After the owner found the map and the channel
  list hard to see together and long lists hard to read (January 2027), the sheet shows one part at a time: a switch
  between "Your porch", "The neighborhood" and "Time" (remembered; the timeline is the third part, so no row sits
  between the header and the list), a tighter header, lower rows with group headings that stay in view, and a starting
  height of a little over half the screen so the map and the first rows show together. Sized for an iPhone 15 in Safari
  (about 393 by 660 px visible): three channel rows at the starting height, eight at full height. Text fields are 16 px
  on phones so iOS does not zoom the page when one is tapped. Nothing was reworded or removed; wide screens are unchanged. Checked in a phone-sized
  browser window with demo data, still not on a real phone.
- **A fresher look (January 2027, owner: "the whole UI/UX is open to your improvements").** Headings are in plain case
  instead of small capitals; each channel's activity bars are in that channel's colour; the facts in a channel's view
  are a grid with the label over the value.
- **One switch on every width.** The panel shows "Your porch" or "The neighborhood" on wide screens too, so phone and
  desktop work the same way (owner: "carry this into the desktop view too, so they are cohesive"). Wide screens keep
  their timeline beside the map, so "Time" is a part of the switch only on phones.
- **A knock opens nothing over the map** (owner: "instead of the new window for knocks, couldn't we just pulse the Your
  porch button?"). "Your porch" pulses and keeps a dot until it is looked at. The card shows the knock, one line saying
  what the porch is doing about it (waiting, dark, out of reach, another porch answered: the same words as before) and
  then its answers. The details panel (the way in, the signal) opens from that line on a wide screen; on a phone the
  line opens #porchlight. This replaces the slide-out that used to open by itself.
- **Repeater names beside a passing message** are drawn only when the map is zoomed in close (zoom 10.5 and up) and not
  on a phone. The owner asked whether they help; on a wide view they pile up, while the channel and where the post
  started are on the message itself and each message's route is in the channel's list. Repeaters still light up.
- **Size of the plugin's data.** Bounded: the index lists at most 100 posts per channel plus a count per channel per
  hour (about 50 KB on the repeater it was developed on). `runtime.json` is read by the page every 5 seconds while
  its tab is visible.
