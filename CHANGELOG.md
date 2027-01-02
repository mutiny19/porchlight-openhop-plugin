# Changelog

## 0.15.6

The Region scope fix of 0.14.5, and a page that works on a phone. Apart from that fix, what a porch hears, answers
and sends is the same as in 0.15.5.

- **The region that was checked is the region a post is sent with.** Porchlight asks the Repeater its version right
  before a scoped post. If the settings changed while that answer was on its way, the region before was the one
  checked and the region after was the one used; an invalid one has no key, so the post went out unscoped. The region
  is now read once for the check and the post. If it changed in between, to anything, that post isn't sent, and the
  next one uses the new setting. (Found in the openHop catalogue review of 0.14.4 and fixed there in 0.14.5.)
- **A freshly installed porch answers its first knocks.** After a fresh install Porchlight reads the last two days of
  #porchlight back from openHop's log. Answers it read there were counted as given at the moment they were read, so
  for two minutes it took them for another porch answering just now and stayed quiet to those people. They are now
  counted from when they were sent. The same held, less visibly, for posts read after time away. Found by removing
  and reinstalling on a live repeater.
- **One part of the panel at a time.** A switch at the top shows "Your porch" or "The neighborhood", on every screen.
  The channel list is one tap away and gets the whole panel, instead of sitting under a long strip.
- **A phone.** The panel is a sheet that starts a little over half way up, so the map and the first channels show
  together. The timeline is the switch's third part, "Time". Sized for a phone the size of an iPhone 15.
- **A knock opens nothing over the map.** "Your porch" pulses and keeps a dot until it is looked at. Its card shows
  the knock, a line saying what the porch is doing about it, and then its answers. The panel with a knock's details
  (the way it came in, the signal) opens from that line on a wide screen.
- **Repeater names beside a passing message** show only when the map is zoomed in close, and not on a phone. The
  channel and where the post started are still on the message.
- **A fresher look.** Headings in plain case, each channel's activity bars in that channel's colour, and the facts in
  a channel's view as a grid.
- **Settings that say what they do.** On The porch, each setting has one plain line under it, and its full explanation
  opens from "More" (it was behind a small "i"). The settings sit under four headings: What it says, Who it answers,
  Announcements, Where its posts go. The announcement pace shows only while announcements are on. Save and Turn off
  stay in reach as the settings scroll, and Remove has its own place at the end. The how-to and "What it last said"
  fold away, and the setup steps show only while the porch is being lit or when one of them failed. Every setting,
  its choices and what it does are unchanged.
- **Channels and keys says how to add a list.** Its parts are now "Read a hashtag channel", "Read a private channel",
  "Find channels automatically" and "Where the names come from", which lists the three kinds of name list that can be
  added. It also says that a CoreScope can't be added on a porch (porches never contact one; a daily job reads them
  for every porch together) and where to suggest one that is missing.
- **Region scopes starts with this porch's own setting;** the explanation of what a region scope is opens on request.
- **Posts on Public are named on the map.** A passing post is named from the one-byte code it carries, and Public had
  no entry, so its posts showed as an unknown channel, live and in replay.
- **A code shared by two channels** goes to the one with nearly all of the last week's posts (9 in 10, and at least
  5). Otherwise the map says both, "#news or #weather". The channel list was always exact: it reads each post with
  its key.
- **A post on a channel the map can't name** is labelled as the list names it, "Unknown channel 9E", instead of
  "a channel". Channel data packets are named the same way as channel text (they were always "a channel").
- **The sign-in runs out less often, and is one press to get back.** The page renews the openHop sign-in while its tab
  is in the background too (it asks openHop for nothing else there). When the sign-in has run out, a "Sign in to
  openHop" button opens openHop in its own tab, and the Porchlight page carries on by itself once you have signed in.
  Porchlight never sees or asks for the password.
- **Replay shows the day and time** of what it is playing, and plays it in order, oldest first (it began at a random
  moment). It is called what it is, "Replay the last 24 hours" (it said "yesterday"). Its button is now with the
  timeline too ("Time" on a phone), not only in Look and sound.

## 0.15.5

Only the notices changed: what a porch hears, answers and sends is the same as in 0.15.4.

- **A copyright notice and a credit to keep.** A new `NOTICE` file asks copies and modified versions to keep the credit
  "Based on Porchlight, started by HOOP" (GPL section 7(b)). The credit is at the foot of Settings, and each code file
  has a copyright line. The license is still GPL-3.0-only, and nothing changes on air.

## 0.15.4

The map showed other porches where there are none. Only the page changed: what a porch hears, answers and sends is the
same as in 0.15.3.

- **Other porches are no longer drawn on the map.** A porch's post names the area it serves, not where it is. The map
  put a porch at the first repeater that passed its post on, so repeaters with no porch showed one, and when that
  repeater's short id fitted several, it could be any of them. Porches heard are now listed in the panel: the area
  they name, when they were last heard, how many hops away, and which repeater passed them on first, when that is certain.
- **A cut-off area name is the same porch.** A long name can end where its post ends, and each length of it counted as
  another porch.
- **A porch not heard for 7 days leaves the list** (it was 30), so an area name its owner has changed goes sooner.
- **"Another porch heard" is said only for a post from the last few minutes,** not for old ones each time the page opens.
- **The Porches button is gone from the map,** as it has nothing left to show or hide. This repeater's own porch
  still shows as the house with its lamp on.
- **Lists in Settings can be read in dark mode.** An open dropdown list had light text on a light background.
- The page says "neighborhood" and "neighbors", the American spelling, throughout.

## 0.15.3

Two porches in the same town were answering the same knock at the same moment, one of them wrongly.

- **One knock, one answer, when several porches hear it.** Each porch waited longer the farther the asker, and then
  waited for quiet air, which ended at the same moment for all of them and undid the first wait. It also looked for
  another porch's answer only before the quiet wait, not after. Now the air goes quiet first, then each porch waits its
  turn, listening every second: 2 seconds, 6 more per hop to the asker, and 0 to 3 more steps of 6 at random. It looks
  again right before sending. This works beside porches on earlier versions too: they answer, this one stays quiet.
- **If two still start together, one stops.** The answer with more posts goes on (equal ones are settled by their text,
  so both porches agree); the other sends nothing after its first post. The asker gets one whole answer.
- **Answers come a little later:** usually 10 to 40 seconds after the air goes quiet.
- **An area name is a place, up to 26 characters.** It is part of every welcome, and a sentence there left no room for
  channels. The page refuses a longer one. One already saved isn't used: the porch says the name looked up from the
  repeater's location instead (or the saved one shortened), and the page says so.

## 0.15.2

The Region scope fixes of 0.14.4, found in the openHop catalogue review of 0.14.3, and one fix to the page.

- **Save checks what was typed, not what was left after tidying it.** The form removed a leading `#` before the check
  looked at it, so a lone `#` arrived as blank and cleared the region. The form now keeps it, so it is refused and
  nothing is written. **Light the porch** makes the same check. **Turn off** and **Remove** always work and leave the
  saved region as it is. (On this page Region scope is chosen from a list, so this could only happen to a value
  handed to the page's code directly; the code is the same as 0.14.4's.)
- **A version read belongs to the Repeater it was asked of.** An answer to `/api/stats` from the Repeater before,
  arriving after `api_base` or the token changed, was stored as the new Repeater's version, and the reply that had
  been waiting for it went out. A late answer is no longer used and that reply is not sent.
- **Every scoped post asks the Repeater at that moment.** Nothing remembered decides whether a scoped post goes out:
  with a region set, the Repeater is asked its version right before each post (twice per post), and if it can't be
  read just then the post isn't sent. A porch with no region asks nothing, as before.
- **A lit porch that is sending nothing has its way out beside the reason,** in the status line at the top: **Clear
  the region: post to every repeater**. Updating openHop is the other way out, and then posts resume by themselves.
- **Conversation in `#porchlight` is no longer shown as a question.** Any message there that wasn't from a porch slid
  out as "Asked in #porchlight", waiting for an answer the porch rightly never gives to chat. The page now uses the
  porch's own rules for what a request is (a knock, `help`, or one to three `#names` on their own): only those slide
  out and count as asks; anything else gets a note that fades and its line in the panel.

## 0.15.1

Two ways a post could still go out unscoped without warning, found in the openHop catalogue review of 0.14.2. Both are
in every release since Region scope was added (0.13.0). The same two fixes are in 0.14.3, for repeaters staying on
the earlier page.

- **Only a blank field clears Region scope.** A lone `#` used to be read as blank: Save reported success, the region
  was cleared and the next post went out unscoped. It is now an entry like any other that isn't a region: Save refuses
  it, and one already stored stops all posts, with the reason on the porch page, until it is corrected or cleared.
  `#east` still works as `east`.
- **Another `api_base` is another Repeater.** Porchlight remembered the Repeater's version for ten minutes, so after
  `api_base` (or the token) changed, a 1.1.4 Repeater was still taken for the 1.1.5 before it and got a scoped post
  it sends unscoped. The remembered version is now dropped when the address or token changes, and the new Repeater is
  asked for its own before anything is sent; if it can't be read, nothing is sent.
- The page's token, Turn off, Save and Remove code is now exactly 0.14.3's: 0.15.0 named its API token after the
  plugin's address, which came to the same name (`porchlight`), and that one line is back as it was.

## 0.15.0

A new page for the porch's owner. **What Porchlight does on the mesh is unchanged:** the code that listens and answers
in `#porchlight` is the 0.14.2 code, with the same limits, and the page's handling of its API token, Turn off, Save
and Remove is the same code as before.

- **One view.** The page is one screen: a map of what this repeater hears, with one panel beside it. The porch light
  has a switch at the top with its state in words. Lit, this repeater is a house with its lamp on; dark, it says so
  and offers "Light it". The porch's settings, Channels and keys, region scopes and What's new open in that same
  panel.
- **`#porchlight` comes first.** It is the one channel the porch speaks in, so the panel opens on it: whether the porch
  is answering, the last things said there (asks, this porch's answers, other porches), and today's counts.
- **A knock slides out beside the panel.** Who asked and what, when, the way it came in with the repeaters' names, the
  signal; then what the porch said back, each part as it is sent. If it stays quiet it says why when that can be
  known (the porch is dark, the knock came from beyond its brightness, another porch answered first). The knock is
  drawn along the way it came, and the answer goes out from the house to the repeaters within its reach.
- **Porches learning from each other is shown.** A post from another porch that names channels shows as "Learned from
  the porch near …", drawn from where that porch was heard, and the panel lists what other porches have taught this
  one. When a channel's name is found, the places it has been heard light up.
- **The smaller things it does show as notes that fade:** a new channel on the air, a channel's name found, a bot
  spotted, another porch heard, the mesh getting busy and quietening, names fetched, a region scope heard, an update.
- **The neighbourhood.** Every channel the repeater hears, as before: decoded ones first, each with its kind, how many
  messages today and the last day by the hour, in order of last heard, busiest or newest. Opening one shows its facts
  and its last messages with how each arrived, as before, and now where its posts start and travel on the map, a
  chart of the last week, and a QR code and link to join it in the MeshCore app.
- **The map.** The glow marks where posts by people start. Routes are drawn when a channel or repeater is picked. Live
  messages cross the map in their channel's colour, naming each repeater they pass; with Music on, each hop plays the
  next beat of Satie's Gymnopédie No. 1. A timeline looks back over the last day, 3 days, week or month.
- **The porch's settings are the same settings, with the same words,** in the panel instead of a window. Choosing a
  brightness shows the repeaters within that many hops. **Region scope is now chosen, not typed:** none stays the
  default, the choices are the regions this repeater carries in openHop, and choosing one says how many neighbours
  carry it and that a scope never changes what the porch hears, only where its own posts travel.
- **Channels and keys:** a hashtag name, an extra name to try or a name source can be added but no longer removed. A
  name is only something to try, and a channel shows only once it is heard here, so removing one would only keep the
  porch from reading a channel. A private channel's key can still be taken off.
- **Region scopes have their own view:** regions heard here lately, tagged messages it can't name yet, names learned
  but not carried here, what the direct neighbours carry, and the regions this repeater carries. A region name can be
  added by hand (the `regions_added` setting). Which regions the repeater carries, and so relays, stays openHop's
  setting: Porchlight reads it and never changes it, and a region suggested in `#porchlight` is only ever a name to
  try. Region names are also learned from what openHop's direct neighbours say they carry
  (`/api/neighbor_scopes`, read at most every ten minutes; Porchlight asks nothing on air for this).

How it is built, for anyone reviewing it:

- **Still one page served by openHop, with no port opened and no database read.** The page now also asks openHop, with
  the dashboard's sign-in, for what openHop already has: the repeaters and where they are
  (`/api/adverts_by_contact_type`), this repeater (`/api/stats`), live packets (`/api/filtered_packets`, every 2.5
  seconds while the tab is visible) and regions (`/api/transport_keys`, `/api/neighbor_scopes`).
- **The plugin adds one small index** to what it writes for the page (`porchlight/mapindex.py`): the newest 100 posts
  of each hashtag channel (when, which channel, a number for the sender, bot or not, the repeaters each came through;
  no text, no names) and a count per channel per hour for four weeks. It is built from the packets the watcher already
  fetches, plus one read of about a month of channel packets at start and whenever a channel's name is found.
- **One thing now comes from the internet when the page is open: the map's background** (land, water, roads, town
  names), fetched by the browser from OpenFreeMap, as on openHop's own maps. It can be switched off under Settings,
  Look and sound; then nothing is asked of any outside server. Without the internet the page still works, on a plain
  background. Before 0.15.0 the page loaded nothing from the internet.
- **Light on the repeater.** Measured on a Raspberry Pi 4: the plugin uses about 100 MB of memory (as 0.14.2 does,
  most of it the list of names) and about 0.3% of one core. The page asks openHop for nothing while its tab is
  hidden. Each page file ships with a gzip copy that openHop serves as it is: about 300 KB the first time the page is
  opened. The index this release adds to the data the page reads every 5
  seconds is 50 to 90 KB and is capped, so it does not grow with how busy the mesh is. The rest of that data is
  unchanged from 0.14.2 and grows with how many channels the repeater has heard: about 200 KB on a two-week-old
  install with 52 channels, about 900 KB on one that has heard 262.
- **What the page lets in.** A hashtag name or extra name typed in is held to the rule the porch already applies to
  names sent on air (letters, numbers, `-` and `_`, at least one letter), and a name source must be the `https`
  address of a `.json`, `.txt` or `.txt.gz` list. Neither can be taken back, so one bad entry adds nothing, and
  each (and a region name) is asked for once more before it goes in: "Press Add again to confirm".
- **On a phone** the panel is a sheet that slides up from the bottom, with the timeline inside it and the map's
  switches in a bar that scrolls sideways.
- **Ships with MapLibre GL JS 4.7.1** (3-Clause BSD), with its licence text; see `THIRD-PARTY-LICENSES.md`.
- The page follows the openHop dashboard's colours and type. Amber stays the porch light.

## 0.14.2

Region names checked against MeshCore's own rule (`RegionMap::is_name_char` in meshcore-dev/MeshCore).

- **Porchlight accepts a strict subset of the region names MeshCore accepts:** letters A-Z and a-z, digits, `-` and
  `_`, up to 30, with one optional leading `#` (`#in` and `in` are the same region). It never sends a name MeshCore
  would reject. Accented letters and symbols such as `^` or `{` stay refused: MeshCore keys are exact bytes, so a name
  typed two ways would be two regions, and posts scoped to a region no repeater carries reach nobody.
- **Only one leading `#`.** `##in` is refused instead of being read as `in`, on the porch page and in the backend alike.
- **Private regions (`$name`) are refused with a clear message:** their keys aren't public, so Porchlight can't scope
  to them.
- Names are case-sensitive, as in MeshCore: `IN` and `in` are different regions.
- Tests check every name Porchlight allows against MeshCore's rule and key derivation.

## 0.14.1

Region scope fixes from the openHop team's review of 0.14.0. Both also affected 0.13.0: an owner could set a region
and have posts go out unscoped, reaching every repeater, without any warning.

- **Region scope needs openHop Repeater 1.1.5 or newer.** Repeater 1.1.4 accepts a scope but sends the post
  unscoped. Porchlight now reads the Repeater's version: on 1.1.4 the Region scope field is locked with a note to
  update openHop, Save refuses a region, and a region already set stops all posts until openHop is updated or the
  field is cleared. An unknown version counts as too old. Without a region, Porchlight works on 1.1.4 as before.
- **A region that isn't a region name is refused.** Save shows a clear error for a name like `east!` instead of
  saving it. One already saved stops all posts, and the porch page says why, until it is corrected or cleared. Before,
  it was treated as empty and posts went to every repeater.
- **Empty still means every repeater**, on any Repeater version.
- Tests for blank, valid and invalid regions on Repeater 1.1.4, 1.1.5 and unknown versions, and that the porch page
  and the backend agree on every case.

## 0.14.0

Suggestions from the openHop team's review of 0.13.0, for a mesh with many porches and other automation on it.

- **Answers only intentional requests.** A message that mentions regions or scopes, or talks about Porchlight
  ("porchlight is great"), is conversation and gets no answer. Requests are a knock (`porchlight`, `knock`), `help`,
  `porchlight regions`, `porchlight region <name>` and messages of only `#names`.
- **One answer per name or region sent in.** When several porches hear it, the nearest that heard the channel's or
  region's traffic answers and the others stay quiet (each porch still learns the names). Before, every porch that had
  heard traffic answered with its own count.
- **A limit per person.** Any one sender gets at most 3 answers in 10 minutes and 6 an hour, every kind together. Past
  that, what they send is still heard and learned, just not answered, so one person or bot can't use up a porch's 30
  posts an hour, and Porchlight and another bot can never keep each other going.
- **Clearer help, always whole.** `help` now reads "Porchlight shows busy channels." / "Heard near Area. Send porchlight
  to list them." / "Add one: send #name. Scopes: porchlight regions, porchlight region <name>". Each line fits one post,
  so help is 3 whole posts even for a 31-character name and a long area; before, the area could spill into a post of
  its own and the scopes line was cut off. Knocking still works (issue #3).
- **Bot traffic: attempt to exclude, or include.** A new choice on the porch page. Attempt to exclude (default) spots
  bots by name ("Weather Bot", "MeshBot", 🤖) and by posts that are mostly automatic replies, signal reports or hop lists.
  Spotted bots are never answered, and a channel where they make half or more of the posts is listed "#name (bots)"
  after the busiest channels instead of taking a top spot. Their posts aren't dropped, so a wrong guess only adds a
  label; the owner's Bot names are still left out entirely. Include turns the guessing off. A work in progress: help
  and pointers to open code that does this well are welcome.
- **No bot-to-bot loops.** A sender that fires requests at Porchlight's posts within 4 seconds, twice in an hour, isn't
  answered for a day. Always on, whatever the Bot traffic setting.
- **Holds back on a busy mesh.** From openHop's packet log: 12 or more packets heard in a minute (a quiet repeater hears
  2 or so). While busy, announcements wait, answers take at most 2 posts with wider gaps,
  and a post that finds no quiet moment is dropped rather than sent into the crowd. The porch page sees the measure.
- **Docs.** The README is up to date and points owners to the openHop catalogue (GitHub builds are for advanced
  users). New CONTRIBUTING.md and AGENTS.md: contributions to Porchlight itself are preferred over forks.

## 0.13.0

Porchlight follows the new [openHop plugin catalogue policy](https://docs.openhop.dev/projects/openhop-repeater/plugin-catalogue-policy/):
it speaks only when it helps, only to people nearby, and never louder than its owner chooses. This release also
fixes the two issues from the catalogue review of 0.12.0. Existing porches stop posting announcements after this update
until their owner turns them on.

- **Turn off stays off.** A Save that finished after Turn off could light the porch again: it wrote back the Light
  request it had read earlier. The porch now acts only on a request newer than the last one it handled, so it stays
  dark until its owner presses Light the porch again, even after a restart.
- **Bots no longer decide the busiest list.** Posts from senders in `ignore_names` and from porches already didn't
  count toward a channel's number, but they still decided which channels showed "100+" and ranked first. A channel
  of mostly bot posts could push a busy people channel off the list. Now "100+" means 100 people's posts inside the
  window, and every other channel is ranked by people's posts only.
- **Bot names on the porch page.** Owners list the senders that are bots (`ignore_names`, which until now could only
  be edited in openHop's raw plugin settings); their posts don't count toward the busiest list and they get no answer.
  The page now says plainly that bots are known by name only, and asks for help with better bot detection on
  [GitHub](https://github.com/mutiny19/porchlight-openhop-plugin/issues).
- **Answers stay near: 4 hops by default.** Porchlight answers knocks and names only from people within 4 repeater
  hops by default. Owners can choose 0, 2, 4, 6 or 8 (the most) on the porch page; 0 = only people
  heard directly. A knock whose path openHop
  couldn't record gets no answer. Porchlight is limited to 30 posts an hour and is meant for discovery and sharing.
- **An answer takes 3 posts at most.** Owners can set 1 to 4 on the porch page. Real answers take 1 to 3; a longer
  list is cut short at the end, and lists are ranked, so the least busy channels go first. Names sent in with the
  same result now share one sentence ("#a, #b added to Porchlight Area"), so three names still fit.
- **Announcements are off by default, and capped when on.** Following the openHop catalogue policy, a porch no longer
  posts unsolicited announcements unless its owner turns them on (Announce new and returning channels, on the porch
  page). Installs updated from 0.12.0 stop announcing too until their owner opts in. Turned on, a porch announces a
  channel heard for the first time, or again after a quiet spell (a `#tornadowatch` that suddenly appears is worth
  hearing about). Neighbouring porches learn the name from the post, so each mesh builds its own list of channels
  from its porches and its people. The owner sets the pace: 1 to 4 an hour (default 2) and 1 to 12 a day (default 6).
  The count survives a restart and sits inside the hourly limit on all posts (30). Answers to knocks are not affected.
- **People can name region scopes.** `porchlight region <name>` (or `scope`) suggests the name of a region scope
  used nearby. Every porch that hears it tests the name against the scoped packets it kept (a year, up to 500) and
  remembers it, matched or not, so `porchlight regions` shows that region by name from then on, including packets
  heard later. One porch answers (`Region in-ind learned: 37 scoped packets heard here`). Each mesh collects the scopes
  really in use from its own people, with no central list, ready for when region scopes become common. Help now ends
  with `Scopes: porchlight regions, or porchlight region <name> to add`.
- **Listening has no hop limit; answering does.** Channels, names and region names sent in are heard and recorded
  however far away they came from; only people within the owner's hop limit get an answer.
- **Optional region scope.** Owners whose mesh uses region scopes can enter one on the porch page; every post then
  carries that scope and only repeaters carrying the region relay it. Empty by default: posts are a plain flood that
  every repeater relays, so nobody on a mesh without scopes is left out. Use it with care: a scope can keep answers
  from newcomers and travellers who don't know the local scopes yet, the people Porchlight is for. Porchlight's
  `porchlight regions` answer shares the scopes it hears, which helps people learn them.
- **Every message Porchlight can send** is listed in [docs/MESSAGES.md](docs/MESSAGES.md), typical and longest, with
  its trigger and size, generated from the code (a test keeps it current). An answer cut short by the post cap now
  ends with an ellipsis instead of a stray comma, and a channel heard here is confirmed in one post
  (`#name added to Porchlight Area, 23 msgs here`). Several names sent at once share one sentence.
- **What's new on the porch page.** The header shows the installed version; it opens these notes, and is marked
  after an update until read.

## 0.12.0

- **The owner sets the busiest list on the porch page** ([#1](https://github.com/mutiny19/porchlight-openhop-plugin/issues/1)):
  how many channels to list (3 to 10, default 4) and over what window (a day to a week). 3 is the least an owner can
  pick; a porch that has heard fewer channels lists what it has.
- **Busy channels show "100+".** A channel keeps its last 100 messages, so a channel with more than that in the
  window used to show only the part still kept (and lose places to quieter channels). Now it shows `#name 100+` and
  ranks above every channel with an exact count; channels at 100+ are ordered by how many people posted.
- **Busiest is ranked over 7 days and "new" covers 3 days** (were 3 and 7). Installs that still have the old defaults
  saved (`top_hours` 72, `newest_days` 7) move to the new ones; a window the owner saves on the porch page is kept.
- **Announcements say why** ([#2](https://github.com/mutiny19/porchlight-openhop-plugin/issues/2)):
  `#name (heard for the first time near Area)` or `#name (heard again near Area after 9 days)` instead of
  `#name (Area)`. The new text keeps the `#name (...)` shape, so porches on 0.11.x still recognise it and stay quiet.
- **Fewer double announcements.** Two porches could announce the same channel seconds apart: the check for another
  porch's announcement ran before the wait for quiet air. It now runs again right before sending, after one more look
  at the packet log.
- **Clearer instructions on the porch page** ([#3](https://github.com/mutiny19/porchlight-openhop-plugin/issues/3)):
  what people can send in #porchlight and what the porch posts without a knock, plus a Save button for the area name
  and the busiest-list settings. The on-air `help` answer is unchanged.

## 0.11.3

Fix from the third catalogue review.

- **A Remove failure recorded by the page holds after Connect again.** When openHop refused Porchlight's token, the
  page removed the companion with the owner's sign-in and recorded any failure in the settings. After Connect again
  the backend could retry, see openHop's empty in-memory list and report success while the companion might still be
  saved. Now the backend counts a failure recorded by either path, so its retry follows the same rule (a delete that
  succeeds, or an empty list after openHop restarted), and it reports which failure it cleared. The page drops its own
  failure, and revokes the token, only when the backend confirms it covered that failure; otherwise the page checks
  for itself and keeps the failure and the token.

## 0.11.2

Fixes from the second catalogue review.

- **Missing settings no longer erase private channels.** If `config.json` is missing when Porchlight starts on an
  existing install, it keeps the saved channels and their messages and reads the settings again on the next pass,
  instead of applying empty settings. After three tries the page says the settings file is missing. A genuinely fresh
  install (no settings ever saved) starts as before.
- **Turn off cancels sends already under way.** Turn off and the moment of sending exclude each other: once Turn off is
  done, no post that hadn't yet reached openHop's send API goes out, including one waiting on the channel-slot check,
  and none of an answer that was asked before the Turn off, even if the porch is lit again meanwhile.
- **Asking for one part again (`porchlight 1 of 2`) waits its turn.** It goes out after any answer already under way and
  is checked against the hourly cap the same way, so it can't use a post that answer still needs.
- **A failed Remove stays failed.** A delete that fails is reported even if openHop's companion list then comes back
  empty (openHop can drop it from the list and still keep it in its saved config). The failure is kept, so Remove can
  try again, and clears when a later delete succeeds or the list is still empty after openHop restarts. The page's own
  fallback (when openHop refuses Porchlight's token) works the same way and keeps the token for the retry.
- Documented: if saving the hourly count fails right after a post, a restart can forget that post (README, Safety).

## 0.11.1

Fixes from the openHop plugin catalogue review.

- **The hourly cap counts every transmission and survives a restart.** Porchlight no longer resends answers, so
  `max_posts_per_hour` covers everything it sends. The last hour's posts are kept in `porch.json`, so restarting
  doesn't reset the count.
- **No resends, and porches never contact CoreScope.** The resend check depended on hearing a relay, and the relay
  that carried a post is often out of the repeater's hearing, so it mostly resent answers people already had. Removed
  with it: the `reach_check_url`, `reach_observer` and `local_repeaters` settings and the CoreScope name-source type
  (an existing CoreScope source shows as failed, with a note to remove it). CoreScope names now reach every porch
  through the shared names catalogue below.
- **Turn off works while openHop's API fails.** Turn off, Remove and Light the porch are handled on every pass even
  when reading the packet log fails (a refused token, an openHop restart).
- **Private channel keys follow the settings.** A changed key replaces the old one, and a removed private channel goes
  with its key and messages, including from the saved state. A settings file caught mid-write no longer counts as
  empty settings, not even while Porchlight starts.
- **Remove always finishes.** A companion that isn't there (the porch was never lit, or an earlier Remove deleted it)
  counts as removed, so the page goes on to revoke the API token.
- **The API token is never forgotten while it may still work.** If revoking it fails, the page says so and keeps the
  token and its id so Remove can try again; a token openHop no longer has (404) counts as revoked. If Connect makes a
  token but can't save the settings, it revokes that token.
- **Remove works after the token was revoked outside Porchlight.** When openHop refuses Porchlight's token, the page
  removes the companion with the owner's dashboard sign-in, so Remove still finishes.
- The settings dialog's API token field is gone (0.10.2 removed it from the porch dialog only): a pasted token has
  no id, so Remove couldn't revoke it. **Connect** is the only way in.
- **One shared names catalogue.** Porches get channel names from one place, rebuilt daily by a GitHub job: the community
  channel catalog and the names public CoreScope instances have seen, plus the extended guess list. A porch reads a
  small index daily and downloads only a part that changed, checked against its SHA-256. Names are only ever added.
  CoreScope is read once a day by the job, never by porches. A name in the catalogue is only tried: a channel still
  counts as new on a porch only when that porch first decodes it. New default `name_sources`; an existing install
  keeps its own list until it adds the new source.
- **An answer goes out whole or not at all at the hourly cap**, never stopping half way.
- **Nothing in an answer is cut.** Channel lists, the newest names, new regions, help and replies to names sent in
  go out in full; what doesn't fit one message continues in the next (cut between channels, never inside one). Only
  the first message carries `@[who]`, which leaves more room in the rest; follow-ups have their `2/3` label.
- **Names sent in: every porch that heard the channel answers.** Each says what its own repeater heard. Porches that
  heard none of the names stay quiet, except the nearest one confirms the names were added when nobody else answered.
- **Porches never answer each other, even under another name.** Besides ignoring senders named Porchlight, a porch
  ignores anything shaped like Porchlight's own output (`@[who] ...` answers, `2/3` parts, `#name (Area)`).
- **`knock` and `knock knock` are knocks too**, when they are the whole message ("knock it off" is not).
- Tests for each of these, including the page's token handling run in node against a fake openHop.

## 0.11.0

- **Updates for GitHub installs.** openHop checks for updates only for plugins installed from its catalogue, so a
  wheel installed with **Install wheel** never heard of a new version. Porchlight now checks this repository's latest
  release once a day and, for those installs only, shows **Update to x.y.z** on its page. One press downloads the
  wheel (from this repository only, a code constant), checks its SHA-256 against the release, and installs and
  restarts it through openHop's plugin API. Catalogue installs are left to openHop.
- **Finds openHop's API by itself.** `api_base` now defaults to empty, meaning: read `http.port` and `http.host`
  from openHop's config, falling back to `127.0.0.1:8000`. A moved port or the Home Assistant add-on needs no
  setting. An `api_base` you set still wins.
- README: install from the catalogue or straight from GitHub, Home Assistant notes, how updates work.

## 0.10.2

- Lighting the porch sets the companion's path hash mode to the repeater's own. New companions start on 1-byte paths,
  so a repeater using 2-byte paths had a companion that didn't match it. To pick up a later change, light the porch again.
- **Remove** says "Removed" and revokes the token only once the companion is really gone. If Porchlight doesn't confirm
  it, or openHop refuses, the page says so and keeps the token so Remove can be tried again.
- The optional token field is gone: **Connect** is the only way in, so Remove can always revoke the token.

## 0.10.1

- Names dropped from a name list (or a removed source) stop being tried right away, instead of at the next
  settings change.

## 0.10.0 (not released)

- **Extended name list:** about 170,000 likely hashtag channel names (numbers, everyday words, places, and the
  `#townmesh` / `#town-wx` / `#de-town` patterns people use), built by `tools/build_names.py`, attached to every
  release and downloaded weekly by every porch as the default name source "Porchlight extended names".
- Topics people name channels after, beyond places and words: `tools/topics.txt` (radio services like `#gmrs`,
  `#frs`, `#murs`, ham modes and nets, emergency and weather, LoRa hardware, hobbies), with plurals, plus topic
  suffixes on big places (`#ohio-skywarn`, `#indianapolis-gmrs`).
- New name source type `list`: a plain-text file, one name per line, optionally gzipped.
- A guessed name must decode to a real channel message (sender, text, timestamp after 2020), so a big list can't
  produce false channels.
- New names are tried only against stored messages with the same channel hash (seconds instead of hours).

## 0.9.2

- Light the porch tries up to three times, each with a new key and a free port. Until openHop restarts, a deleted
  companion keeps its one-byte key prefix reserved, so a new companion whose random key repeats it is saved but
  never started.

## 0.9.1 (not released)

- Light the porch picks a companion port nothing is listening on, and counts the porch as lit only when openHop
  knows the companion by name. openHop keeps a deleted companion's port busy until it restarts, so after Remove a
  new companion on the same port never started and every post failed with 404.
- A post that fails because openHop no longer knows the companion turns the porch off with a clear reason.

## 0.9.0 (not released)

- **Connect button.** Porchlight creates its own openHop API token (named `porchlight`) with the dashboard sign-in, so
  setup is Connect, then Light the porch. Pasting your own token still works.
- **Remove** now also revokes the token Connect made, after the companion is deleted, so uninstalling leaves nothing
  behind in openHop.
- The plugin page loads nothing from the internet (system fonts), so it works on an off-grid repeater.
- The built-in name list is general words only; local place names come from the name sources.
- The manifest's default settings now match `config.default.json`; tests check the versions and defaults agree.
- A fresh install announces nothing for its first 30 minutes: its first scan names many channels at once, and
  that isn't news (no burst of posts in #porchlight).
- Light the porch works on a repeater with no location set, as long as an area name is typed.
- Logo (`ui/logo.svg`).

## 0.8.1

- Every post fits one 99-byte packet; longer answers go out as numbered parts (`1/2`), spaced apart.
- A resend is the identical packet (same text and timestamp), so nobody sees it twice.
- Optional CoreScope check (`reach_check_url`, `reach_observer`) before resending.
- Help and a knock in the same minute both get an answer.

## 0.8.0

- First release as a stand-alone openHop plugin: Porchlight answers in `#porchlight` through its own companion.
