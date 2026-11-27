# Symbol Sources for T-Rex Talk

## Integration Goal

We want to integrate open-source symbol libraries into the T-Rex Talk system, most likely surfaced through a theoretical GUI setup interface where teachers/parents could browse and select symbols when configuring menus and buttons. This would replace the current manual process of sourcing BMP images individually.

---

## AACIL -- AAC Image Library

Website: https://aacil.neocities.org/
About: https://aacil.neocities.org/about

Founded January 2024 by M. Scharnke and a cohort of Disabled, AAC-user symbol artists. This is a community-driven library made BY AAC users, FOR AAC users.

Key facts:
- 10,800+ symbols and growing
- Every image is coded into the site by a symbol AAC user
- Every image is drawn by a Disabled person; most are drawn by AAC users themselves
- All contributors are volunteers
- Focus areas: disability, identity, and "niche" topics that mainstream symbol sets overlook
- Integrated with Global Symbols database (https://globalsymbols.com/symbolsets/aac-image-library)
- Accessible through some AAC apps via Global Symbols (CBoard, FlexSpeak)

Why AACIL matters for T-Rex Talk:
- Created by the community it serves -- authenticity and relevance
- Covers topics (disability identity, niche needs) that commercial sets skip
- Already integrated into the AAC ecosystem via Global Symbols
- Volunteer/open ethos aligns with our open-source mission

TODO: Visit the site directly to confirm exact licensing terms, download formats (PNG? SVG?), and whether bulk download or API access is available. The Global Symbols integration may provide a programmatic path to access symbols.

---

## Other Open Symbol Libraries Worth Considering

### ARASAAC
- Website: https://arasaac.org
- ~13,000 colorful symbols
- License: CC BY-NC-SA
- Widely used internationally, available in many languages
- Government of Aragon (Spain) funded
- The most established open AAC symbol set

### Mulberry Symbols
- Website: https://mulberrysymbols.org
- ~3,000+ symbols in SVG format
- License: CC BY-SA (very permissive -- allows commercial use)
- Designed specifically for adult AAC users
- Scalable SVG format is ideal for different screen sizes
- Note: described as unmaintained, but the existing set is solid

### OpenSymbols / OpenAAC
- Website: https://www.opensymbols.org / https://www.openaac.org
- Aggregator: pulls from ARASAAC, Mulberry, Sclera, and others
- 50,000+ symbols accessible through one interface
- Part of the OpenAAC Initiative to lower barriers for AAC adoption
- May offer API access for programmatic integration

### Sclera Symbols
- ~11,000 symbols
- License: CC BY-NC
- High-contrast white-on-black style
- Good for users with visual processing differences

### Cboard Symbol Library
- Website: https://picseepal.com/pages/cboard-free-symbol-library
- Free symbol library associated with Cboard open-source AAC app

---

## Integration Architecture Ideas

For the theoretical GUI setup interface:

1. Symbol Browser: Let users search/browse symbols from multiple libraries when setting up menu buttons
2. Auto-convert: Download selected symbols and convert to BMP format (T-Rex Talk's native image format) at the correct resolution (80x120 for buttons, 320x240 for backgrounds)
3. Board Generator: Automatically compose background board images from selected individual symbols
4. Offline Cache: Download symbol packs to SD card for offline use on the device
5. Global Symbols API: If available, could provide a single integration point for multiple libraries

---

## AI-Generated Symbols: Pros, Cons, and Considerations

### The Case For AI Generation

- Infinite customization: generate symbols for ANY concept, including highly personal or niche situations
- Match a specific art style consistently across a whole board
- Generate symbols on-demand when no library has what you need
- Could generate combinational concepts (liquid + brown = chocolate milk) that don't exist in any library
- Useful for rapid prototyping new boards

### The Case Against AI Generation (and why established libraries are preferred)

Recognition through consistency: The most important argument against AI art for AAC symbols is that AAC symbols build meaning through REPEATED USE and SHARED UNDERSTANDING. When a child learns that a specific water symbol means "water," that exact same image needs to appear every time -- on their device, on their paper board, in their classroom, at home, at therapy. AI generates a NEW image every time. Even with the same prompt, the output varies. This fundamentally undermines the consistency that AAC users depend on.

Shared vocabulary across settings: Standard symbol libraries (ARASAAC, PCS, Mulberry, AACIL) create a shared visual language. A teacher, a parent, and a therapist can all use the same symbols. When a user moves between contexts -- school, home, hospital -- the symbols stay the same. AI-generated images are unique to one device and one moment.

Community recognition: Many AAC users communicate with people who recognize standard symbol sets. A communication partner who has seen ARASAAC symbols before can understand a new board faster because the style is familiar. AI art has no such shared familiarity.

The "AI art" stigma: There is meaningful community pushback against AI-generated art, particularly in disability and accessibility communities. AACIL specifically emphasizes that every image is drawn by a Disabled person -- this human authorship is a core value, not just a process detail. Using AI-generated symbols could alienate the very community the tool serves.

Quality and appropriateness: AI image generators can produce symbols that are ambiguous, culturally inappropriate, or confusing. A trained symbol artist designing for AAC understands the visual clarity requirements (high contrast, simple composition, unambiguous meaning) in ways that general-purpose AI models do not.

### Recommended Approach

Use established symbol libraries as the PRIMARY source -- they provide consistency, shared understanding, and community trust. Reserve AI generation as a SUPPLEMENT for:
- Highly personal symbols (a photo of "my dog" or "my classroom")
- Extremely niche concepts where no library symbol exists
- Rapid prototyping / placeholder images while waiting for proper symbols
- Generating background boards or decorative elements (not communication symbols)

When AI generation is used, the generated image should be SAVED and REUSED (never regenerated), so it becomes a consistent symbol for that user.

---

## Action Items

- [ ] Visit https://aacil.neocities.org/ directly to catalog available categories and confirm licensing/formats
- [ ] Investigate Global Symbols API for programmatic access to AACIL and other libraries
- [ ] Check OpenSymbols API documentation
- [ ] Design mockup of GUI symbol browser for the setup interface
- [ ] Determine BMP conversion pipeline (SVG/PNG to indexed BMP at device resolution)
- [ ] Consider how symbol packs could be distributed via SD card installer
- [ ] Document any licensing requirements for bundling symbols with the device
