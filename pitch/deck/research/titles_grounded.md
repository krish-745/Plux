# Grounded slide titles: what Apple and McKinsey actually put on screen

Compiled 2026-12-10 for the Plux deck (team 5709). Every quoted string below was checked against a primary source in this session. Nothing is paraphrased or reconstructed. Where something could not be checked, it is left out and the gap is stated.

**How the Apple keynote text was collected.** Apple serves its keynote films from `events-delivery.apple.com`. I pulled every third I-frame (one frame every 6 seconds) from three keynotes, ran OCR to find frames with text, and then **looked at every listed frame myself on contact sheets** to read the text. OCR was only used to find candidates. Narration comes from Apple's own English caption track on the same stream, so slide and speech line up by timestamp.

Coverage, honestly stated:
- WWDC25 keynote (June 2025): full film, 924 frames.
- Apple Event, September 9 2025 (AirPods Pro 3, Apple Watch, iPhone 17, iPhone Air, iPhone 17 Pro): full film, 719 frames. I identified the event from its content; the stream is listed on apple.com/apple-events.
- WWDC24 keynote: first ~20 minutes only (202 frames). The download was stopped to save time.
- **Not covered:** keynotes from 2019 to 2023, and WWDC session slide PDFs. A slide shown for less than about 6 seconds can be missed. So the keynote counts describe 2024 to 2025 Apple, not 2019 to 2025.

---

## (a) Source corpus

### a1. Apple keynote on-screen text (82 slides, all frame-verified)

Sources:
- WWDC25: https://developer.apple.com/videos/play/wwdc2025/101/ (stream `https://events-delivery.apple.com/0705ssefukzgmvtafvdghmccmofevkcb/m3u8/vod_index-joowRJLcCBPCthnkzxWwyZCUDqDsNaCG.m3u8`)
- WWDC24: https://developer.apple.com/videos/play/wwdc2024/101/ (stream `https://events-delivery.apple.com/1505clvgxdwlbjrjhxtjdgcdxaiabvuf/m3u8/vod_index-LHDoZDhTrsKLsbrZKqYpbWraixsWQHkw.m3u8`)
- SEP25: https://www.apple.com/apple-events/ (stream `https://events-delivery.apple.com/1208epinirnubocgyngedcvpuacuxred/m3u8/vod_index-LCdGPniMnwieLjznjgFWrHbmwmHmTsZBx.m3u8`)

Name supers ("Alan Dye / VP, Human Interface"), app screenshots and UI shown inside demos are excluded. A list of lines on one slide counts as one slide.

| # | Event | On-screen text (` / ` = separate line) | Form | Words |
|---|---|---|---|---|
| K1 | WWDC25 | iOS / watchOS / tvOS / macOS / visionOS / iPadOS | label | 6 |
| K2 | WWDC25 | Highest-rated original programs | label | 3 |
| K3 | WWDC25 | Writing Tools / Genmoji / Image Playground / Clean Up in Photos / Visual intelligence / Natural language search in Photos / Create a memory movie | label | 20 |
| K4 | WWDC25 | Foundation Models framework | label | 3 |
| K5 | WWDC25 | French / German / Italian / Portuguese (Brazil) / Spanish / Chinese (Simplified) / Japanese / Korean / English / Danish / Dutch / Norwegian / Portuguese (Portugal) / Swedish / Turkish / Chinese (Traditional) / Vietnamese | label | 21 |
| K6 | WWDC25 | Call Screening | label | 2 |
| K7 | WWDC25 | Screening tools | label | 2 |
| K8 | WWDC25 | Backgrounds / Polls / Apple Cash in groups / Group typing indicators / Screening | label | 10 |
| K9 | WWDC25 | Image Playground API | label | 3 |
| K10 | WWDC25 | Live Translation | label | 2 |
| K11 | WWDC25 | Call Translation API | label | 3 |
| K12 | WWDC25 | Lyrics Translation | label | 2 |
| K13 | WWDC25 | AutoMix | label | 1 |
| K14 | WWDC25 | App Intents | label | 2 |
| K15 | WWDC25 | Workout Buddy | label | 2 |
| K16 | WWDC25 | Smart Stack | label | 2 |
| K17 | WWDC25 | Mute incoming calls / Silence timers and alarms / Close the Smart Stack | label | 11 |
| K18 | WWDC25 | Automatic Sign-In API | label | 3 |
| K19 | WWDC25 | Continuity | label | 1 |
| K20 | WWDC25 | Shortcuts | label | 1 |
| K21 | WWDC25 | Intelligent actions | label | 2 |
| K22 | WWDC25 | On device / Private Cloud Compute | label | 5 |
| K23 | WWDC25 | Actions | label | 1 |
| K24 | WWDC25 | Quick keys | label | 2 |
| K25 | WWDC25 | Experiences / Enterprise / Accessories / Content | label | 4 |
| K26 | WWDC25 | Protected Content / Window Follow Mode / Stereoscopic Main Camera / Camera Region | label | 10 |
| K27 | WWDC25 | Audio and video | label | 3 |
| K28 | WWDC25 | Record studio-quality vocals | label | 3 |
| K29 | WWDC25 | Local capture | label | 2 |
| K30 | WWDC25 | Background Tasks API | label | 3 |
| K31 | WWDC25 | Write code / Write tests / Write documentation / Iterate on design / Fix errors | label | 11 |
| K32 | WWDC25 | Platforms State of the Union | label | 5 |
| K33 | WWDC25 | iOS 26 / watchOS 26 / tvOS 26 / macOS 26 / visionOS 26 / iPadOS 26 | label | 12 |
| K34 | WWDC25 | Apple Intelligence | label | 2 |
| K35 | WWDC25 | Real App Store reviews | label | 4 |
| K36 | WWDC25 | Shot on iPhone. Edited on Mac. | fragment pair | 6 |
| K37 | WWDC24 | Presumed Innocent / New Series | label | 4 |
| K38 | WWDC24 | Severance / New Season | label | 3 |
| K39 | WWDC24 | visionOS / iOS / Audio & Home / watchOS / iPadOS / macOS | label | 8 |
| K40 | WWDC24 | 1.5 million / Compatible apps | number + caption | 4 |
| K41 | WWDC24 | Volumetric APIs | label | 2 |
| K42 | WWDC24 | Enterprise APIs | label | 2 |
| K43 | WWDC24 | Final Cut Pro | label | 3 |
| K44 | WWDC24 | Immersive Video | label | 2 |
| K45 | WWDC24 | Available / July 12 / Australia / Canada / France / Germany / United Kingdom | label | 9 |
| K46 | SEP25 | “Design is not just what it looks like and feels like. Design is how it works.” / Steve Jobs | quoted sentence | 18 |
| K47 | SEP25 | 2x / Active Noise Cancellation vs. AirPods Pro 2 | number + caption | 8 |
| K48 | SEP25 | Heart rate sensing | label | 3 |
| K49 | SEP25 | 8 hours / Active Noise Cancellation | number + caption | 5 |
| K50 | SEP25 | 10 hours / Transparency with Hearing Aid enabled | number + caption | 7 |
| K51 | SEP25 | 1.3 billion / Adults worldwide impacted by hypertension | number + caption | 7 |
| K52 | SEP25 | 5 million / Nights of sleep data | number + caption | 6 |
| K53 | SEP25 | 100% recycled titanium | number + caption | 3 |
| K54 | SEP25 | All-day battery life | label | 3 |
| K55 | SEP25 | 2x / Faster charge | number + caption | 3 |
| K56 | SEP25 | 15 minutes / 8 hours | number + caption | 4 |
| K57 | SEP25 | Largest display ever in an Apple Watch | label | 7 |
| K58 | SEP25 | Always-On display | label | 2 |
| K59 | SEP25 | 100% recycled aluminum | number + caption | 3 |
| K60 | SEP25 | Messages and Find My / via satellite / With an active cellular plan | label | 11 |
| K61 | SEP25 | 3x / Better scratch resistance | number + caption | 4 |
| K62 | SEP25 | 16-core Neural Engine / Power-efficient AI inference / Increased memory bandwidth / Improved performance | label | 11 |
| K63 | SEP25 | 5-core GPU / Hardware-accelerated ray tracing / Mesh shading / MetalFX Upscaling | label | 9 |
| K64 | SEP25 | 50% charge in 20 minutes | number + caption | 5 |
| K65 | SEP25 | Pre-order / Today | label | 2 |
| K66 | SEP25 | Super Retina XDR display / 6.5 inches / ProMotion up to 120Hz / Always-On display at 1Hz / 3000 nits peak outdoor brightness | label | 19 |
| K67 | SEP25 | 4x / More resistant to cracks | number + caption | 5 |
| K68 | SEP25 | More durable than any previous iPhone | label | 6 |
| K69 | SEP25 | Fastest CPU in any smartphone | label | 5 |
| K70 | SEP25 | Most power-efficient iPhone ever | label | 4 |
| K71 | SEP25 | 48MP Fusion camera system | label | 4 |
| K72 | SEP25 | Easier to use / Better security / Saves space | label | 7 |
| K73 | SEP25 | Adaptive Power Mode | label | 3 |
| K74 | SEP25 | 40 hours of video playback | number + caption | 5 |
| K75 | SEP25 | 20x / Greater than titanium for thermal conductivity | number + caption | 7 |
| K76 | SEP25 | 40% / Better sustained performance | number + caption | 4 |
| K77 | SEP25 | Best battery life ever in an iPhone | label | 7 |
| K78 | SEP25 | Pro camera | label | 2 |
| K79 | SEP25 | 56% / Larger than the previous generation | number + caption | 6 |
| K80 | SEP25 | Dolby Vision HDR / 4K120 / ProRes Log / ACES / ProRes RAW / Genlock | label | 10 |
| K81 | SEP25 | iPhone 17 Pro / From $1099 / 256GB / iPhone 17 Pro Max / From $1199 / 256GB | number + caption | 13 |
| K82 | SEP25 | Pre-order / Friday | label | 2 |


### a2. Apple narration while the slide is up (caption track, same stream)

Caption cues are joined into the spoken sentence. Times are seconds into the film, plus or minus 6 s.

| Event, t | On screen | What the presenter says |
|---|---|---|
| WWDC25, 4012 | Experiences / Enterprise / Accessories / Content | "visionOS 26 is packed with groundbreaking spatial experiences, powerful features for enterprise, expanded input with new spatial accessories, and exciting spatial content to enjoy." |
| WWDC25, 1339 | Call Screening | "Now, when you receive a call from an unknown number, Call Screening helps you quickly gauge whether it's something important or just another pesky telemarketer." |
| WWDC25, 1687 | Live Translation | "To help you communicate across languages, we're introducing Live Translation." |
| WWDC25, 2558 | Workout Buddy | "watchOS introduces an exciting new fitness feature, Workout Buddy." |
| WWDC25, 372 | Foundation Models framework | "...with a new Foundation Models framework. This gives developers direct access to intelligence that's powerful, fast, built with privacy, and available even when you're offline." |
| WWDC25, 3573 | On device / Private Cloud Compute | "You can access Apple Intelligence models on device, with Private Cloud Compute, or use ChatGPT if you wanna tap into its broad world knowledge and expertise." |
| SEP25, 354 | 2x / Active Noise Cancellation vs. AirPods Pro 2 | "This significantly improves performance, delivering twice the ANC compared to the previous generation, which were already amazing!" |
| SEP25, 1171 | 1.3 billion / Adults worldwide impacted by hypertension | "It impacts approximately 1.3 billion adults worldwide." |
| SEP25, 1285 | 5 million / Nights of sleep data | "And over five million nights of sleep data from the Apple Heart and Movement Study were used to develop and test the scoring algorithms." |
| SEP25, 1579 | Largest display ever in an Apple Watch | "The result is the largest display ever in an Apple Watch." |
| SEP25, 2624 | 4x / More resistant to cracks | "It is four times more resistant to cracks than our previous back glass." |
| SEP25, 2660 | More durable than any previous iPhone | "All together, these materials make iPhone Air more durable than any previous iPhone." |
| SEP25, 2870 | Most power-efficient iPhone ever | "In fact, iPhone Air is the most power-efficient iPhone we have ever made." |
| SEP25, 3051 | Easier to use / Better security / Saves space | "And compared to that decades-old piece of plastic, eSIM is so much easier to use, has better security, and saves precious space inside iPhone." |
| SEP25, 3573 | 40% / Better sustained performance | "iPhone 17 Pro is able to deliver up to a whopping 40% better sustained performance than iPhone 16 Pro" |
| SEP25, 3789 | 56% / Larger than the previous generation | "...it features a sensor that is 56% larger than the previous generation" |

**What the slide leaves out.** Each slide is the object of the spoken sentence with everything else removed. The subject ("iPhone Air is"), the verb, "you", and every praise word go. "groundbreaking", "powerful", "exciting", "amazing", "whopping" and "precious" are all spoken and none of them appear on screen. Two hedges are also dropped: "approximately 1.3 billion" becomes "1.3 billion" and "over five million" becomes "5 million". For a judged deck we should not copy that habit. Keep qualifiers that make a claim true.

Older pairs from Carmine Gallo, *The Presentation Secrets of Steve Jobs* (2010), transcript tables (https://www.kufunda.net/publicdocs/Presentation-Secrets-Of-Steve-Jobs.pdf), verified in the PDF text. Jobs said "And the third is a breakthrough Internet communications device." The slide read "Breakthrough Internet communicator". He said "No [laughs]. Who wants a stylus? ... Yuck. Nobody wants a stylus." The slide read "Who wants a stylus?" These are 2007 and 2008, outside the 2019 to 2025 window, and are not counted.

### a3. apple.com product-page headlines (47 strings, kept separate)

These are marketing-page headlines, not keynote slides. All 47 were found verbatim in the archived page text (the page splits some across lines, for example "Pro. /" then "Beyond."). `[ ]` marks the large numeral.

- **MacBook Air (M1), 2020** (https://web.archive.org/web/20201124211513/https://www.apple.com/macbook-air/): “Power. It’s in the Air.” · “Small chip. Giant leap.” · “Devours tasks. Sips battery.” · “Plays hard. Works wonders.” · “[3.9X] faster ProRes transcode” · “Up to [5X] faster graphics” · “Up to 18 hours of battery life. That’s 6 more hours, free of charge.” · “No fan. / No noise. / Just Air.” · “Up to 9x faster.”
- **iPhone 13 Pro, 2021** (https://web.archive.org/web/20211014233702/https://www.apple.com/iphone-13-pro/): “Oh. So. Pro.” · “The world’s fastest smartphone chip.” · “More zoom? Boom.” · “Pure. Pro. Power.” · “Up to [2.5 more hours] / of battery life on iPhone 13 Pro Max”
- **iPhone 14 Pro, 2022** (https://web.archive.org/web/20221015013741/https://www.apple.com/iphone-14-pro/): “Pro. Beyond.” · “A display that’s up to 2x brighter in the sun.” · “Up to [3x better] / low-light photos on the Ultra Wide camera” · “65% larger sensor than iPhone 13 Pro” · “24. Breathtaking. Frames. Per. Second.” · “Much more detail. In much less light.”
- **iPhone 15 Pro, 2023** (https://web.archive.org/web/20231015050526/https://www.apple.com/iphone-15-pro/): “Titanium. So strong. So light. So Pro.” · “A monster win for gaming.” · “Up to [20%] faster / GPU now with 6 cores” · “Up to [4x] faster ray tracing than A16 Bionic” · “48MP camera. Megapowerful.”
- **iPhone 16 Pro, 2024** (https://web.archive.org/web/20241013191627/https://www.apple.com/iphone-16-pro/): “Hello, Apple Intelligence.” · “The first iPhone built for Apple Intelligence. / Personal, private, powerful.” · “A18 Pro chip. The brains behind Apple Intelligence.” · “Up to 2x faster hardware-accelerated ray tracing than A17 Pro” · “Up to [33 hours] / video playback on iPhone 16 Pro Max” · “Up to [10 more hours] / video playback on iPhone 16 Pro” · “iOS 18. Customize. Stylize. Mesmerize.”
- **iPhone 17 Pro, 2025** (https://web.archive.org/web/20251015000820/https://www.apple.com/iphone-17-pro/): “A big zoom forward.” · “Up to [8x optical-quality] zoom” · “Up to [39 hours] / video playback on iPhone 17 Pro Max” · “Up to [50% charge in 20 minutes] / with high‑wattage power adapter” · “Up to 50% faster 6‑core CPU” · “iOS 26. New look. Even more magic.” · “Any more pro and it would need an agent.”
- **Apple Vision Pro, 2024** (https://web.archive.org/web/20240215001411/https://www.apple.com/apple-vision-pro/): “Welcome to the era of spatial computing.” · “More pixels than a 4K TV. For each eye.” · “Your apps live in your space.”
- **MacBook Pro page, archived Oct 2025** (https://web.archive.org/web/20251031222628/https://www.apple.com/macbook-pro/): “Happily ever faster.” · “Up to [6x faster] / AI performance than M1” · “Longest battery life ever in a Mac. Up to 24 hours. Hit the road, Mac.” · “AI apps on Mac. Born to run.” · “Liquid Glass. Clearly inspired.”

### a4. McKinsey exhibit and action titles (87 listed, 84 counted)

All 87 were checked in this session. The report PDFs were pulled through web.archive.org because mckinsey.com blocks scripted downloads, then searched with `pdftotext`. The web articles were checked against each exhibit image's `alt` text, which repeats the on-image title word for word. Titles 1 to 61 are the same set as `slide_copy_corpus.md` section B, and all 61 matched. Titles 62 to 87 are new. The last three (2018) are outside the window and are not in the counts. Two titles contain an em dash in the original; they are quoted verbatim.


**Superagency**: https://www.mckinsey.com/~/media/mckinsey/business%20functions/quantumblack/our%20insights/superagency%20in%20the%20workplace%20empowering%20people%20to%20unlock%20ais%20full%20potential%20at%20work/superagency-in-the-workplace-empowering-people-to-unlock-ais-full-potential-v4.pdf

1. (Exhibit 2) Employees are three times more likely to be using gen AI today than their leaders expect.
2. (Exhibit 3) Employees long for more support and training on gen AI.
3. (Exhibit 4) Millennials aged 35 to 44 are AI optimists, with 90 percent indicating confidence in their gen AI abilities.
4. (Exhibit 6) Half of business leaders believe the development and release of gen AI tools is too slow in their organizations.
5. (Exhibit 7) Most C-suite respondents have road maps to guide their gen AI strategies and have begun identifying use cases.
6. (Exhibit 8) Employees have concerns about gen AI—namely cybersecurity risks, inaccuracies, and data leaks.
7. (Exhibit 9) Employees trust their employers most for a safe rollout of gen AI.
8. (Exhibit 10) More than a third of C-suite respondents use benchmarks for gen AI, but with less focus on ethical metrics.
9. (Exhibit 11) Only 1 percent of C-suite respondents describe their gen AI rollouts as mature.
10. (Exhibit 12) Companies’ gen AI spend does not match the economic potential in their industries.
11. (Exhibit 13) Employees in the social sector, aerospace and defense, and public sector are least optimistic about gen AI.
12. (Exhibit 15) Gen AI has not yet delivered significant return on investment for enterprises.
13. (Exhibit 16) Half of C-suite respondents expect gen AI to deliver more than 5 percent revenue growth in the next three years.
14. (Exhibit 18) Six enduring success factors enable tech-business transformations.

**state of AI in 2025**: https://www.mckinsey.com/~/media/mckinsey/business%20functions/quantumblack/our%20insights/the%20state%20of%20ai/november%202025/the-state-of-ai-in-2025.pdf

15. (Exhibit 1) Reported use of AI in at least one business function continues to increase.
16. (Exhibit 2) No more than 10 percent of respondents report scaling AI agents in any individual function.
17. (Exhibit 3) Use of AI agents is most often reported by respondents working in technology, media and telecommunications, and healthcare.
18. (Exhibit 4) Organizations are increasingly using AI in multiple functions.
19. (Exhibit 6) Respondents most often cite benefits from AI in innovation, employee and customer satisfaction, and competitive differentiation.
20. (Exhibit 7) Respondents most commonly report cost benefits from AI activities in software engineering, manufacturing, and IT.
21. (Exhibit 8) Respondents report the greatest revenue benefits from AI in marketing and sales, strategy and corporate finance, and product or service development.
22. (Exhibit 10) High performers set innovation or growth objectives for AI efforts, in addition to efficiency goals.
23. (Exhibit 12) High performers are much more likely than others are to have taken AI agents to the scaling phase.
24. (Exhibit 13) High performers tend to have senior leaders who demonstrate strong ownership and commitment to AI initiatives.
25. (Exhibit 14) Organizations seeing the largest returns from AI are more likely than others to follow a range of best practices.
26. (Exhibit 16) Larger shares of respondents expect AI to affect the workforce size in their organizations’ business functions next year than observed changes last year.
27. (Exhibit 18) Respondents at larger organizations are more likely than peers at smaller organizations to report AI-related hiring in the past year.
28. (Exhibit 19) Inaccuracy is the AI-related risk that respondents most often say their organizations have experienced and are working to mitigate.

**rewiring**: https://www.mckinsey.com/capabilities/quantumblack/our-insights/the-state-of-ai (archived 2025-06-01: https://web.archive.org/web/20250601155357/https://www.mckinsey.com/capabilities/quantumblack/our-insights/the-state-of-ai)

29. (web exhibit) Risk and data governance are two of the most centralized elements of deploying AI solutions, whereas tech talent is often hybrid.
30. (web exhibit) Respondents are about equally likely to say their organizations review all gen AI outputs as they are to say few are reviewed.
31. (web exhibit) Respondents report increasing mitigation of inaccuracy, intellectual property infringement, and privacy risks related to use of gen AI.
32. (web exhibit) Larger organizations are following more adoption and scaling best practices for gen AI deployment than are smaller organizations.
33. (web exhibit) Smaller shares of respondents report difficulty in hiring for AI-related roles, compared with previous years.
34. (web exhibit) Respondents’ organizations have begun reskilling employees due to AI use, and respondents expect increased reskilling in the next three years.
35. (web exhibit) Respondents most often predict that gen AI use will lead to decreased head count in service operations and supply chain management.
36. (web exhibit) While text is the type of content that organizations are most commonly creating with gen AI, they are also experimenting with other modalities.
37. (web exhibit) Organizations increasingly see gen AI’s effects on revenues in the business units using the technology.
38. (Exhibit 13) Respondents increasingly report cost reductions from gen AI within business units using the technology.

**economic potential**: https://www.mckinsey.com/capabilities/mckinsey-digital/our-insights/the-economic-potential-of-generative-ai-the-next-productivity-frontier

39. (Exhibit 1) The potential impact of generative AI can be evaluated through two lenses.
40. (Exhibit 2) Generative AI could create additional value potential above what could be unlocked by other AI and analytics.
41. (Exhibit 3) Using generative AI in just a few functions could drive most of the technology’s impact across potential corporate use cases.
42. (Exhibit 5) Generative AI could deliver significant value when deployed in some use cases across a selection of top industries.
43. (Exhibit 6) As a result of generative AI, experts assess that technology could achieve human-level performance in some technical capabilities sooner than previously thought.
44. (Exhibit 10) Generative AI could have the biggest impact on collaboration and the application of expertise, activities that previously had a lower potential for automation.
45. (Exhibit 11) Advances in technical capabilities could have the most impact on activities performed by educators, professionals, and creatives.
46. (Exhibit 12) Generative AI increases the potential for technical automation most in occupations requiring higher levels of educational attainment.
47. (Exhibit 13) Generative AI could have the biggest impact on activities in high-wage jobs; previously, automation’s impact was highest in lower-middle-income quintiles.
48. (Exhibit 14) Productivity growth, the main engine of GDP growth over the past 30 years, slowed down in the past decade.
49. (Exhibit 15) Generative AI could contribute to productivity growth if labor hours can be redeployed effectively.

**higher education**: https://www.mckinsey.com/industries/education/our-insights/how-technology-is-shaping-learning-in-higher-education

50. (Exhibit 2) Connectivity and community-building tools in colleges and universities had the broadest adoption during the COVID-19 pandemic.
51. (Exhibit 3) Lack of awareness emerges as the top reason new learning tools are not adopted in higher-education institutions.
52. (Exhibit 4) All the learning technologies analyzed are viewed positively by most students.
53. (Exhibit 5) Students in higher education are most excited about tools that make learning more entertaining and efficient.
54. (Exhibit 6) Faculty view learning tools as worth the time and effort it takes to deploy them.

**Skills Revolution**: https://www.mckinsey.com/~/media/mckinsey/industries/education/our%20insights/the%20skills%20revolution%20and%20the%20future%20of%20learning%20and%20earning/the-skills-revolution-and-the-future-of-learning-and-earning-report-f.pdf

55. (Exhibit 2) Demand for Skills Will Vary Depending on Sector
56. (Exhibit 3) Companies Are Largely Focused on Developing Social, Emotional, and Advanced Cognitive Skills
57. (Exhibit 4) Our Research Identified 56 Foundational Skills That Will Help Citizens Thrive in the Future of Work
58. (Exhibit 5) The COVID-19 Pandemic Led to Learning Delays Across the World
59. (Exhibit 7) Economic Impact of the COVID-19 Global Learning Crisis
60. (Exhibit 9) Eight Learning Technologies That Are Enabling Change
61. (Exhibit 11) Barriers to Using Learning Technology for Students and Faculty Include Lack of Awareness, Lack of Deployment Capabilities, and Cost

**https://www.mckinsey.com/industries/education/our-insights/covid-19-and-student-learning-in-the-united-states-the-hurt-could-last-a-lifetime (2020)** (image alt text)

62. The US economy would be significantly larger in 2019 if it had closed achievement gaps in 2009.
63. In all three scenarios, students are at risk for significant learning loss.
64. Learning loss will probably be greater for low-income, black, and Hispanic students.
65. Loss of learning leads to loss of earning.
66. The educational losses caused by COVID-19 could hurt long-term GDP growth.

**https://www.mckinsey.com/industries/education/our-insights/how-covid-19-caused-a-global-learning-crisis (2022)** (image alt text)

67. We used UNESCO data to measure educational disruption across the globe.
68. Students in some regions may be more than a year behind, while in others, they may lag by four to seven months.
69. Regional averages hide significant variation by country.
70. Even before the pandemic, students in some countries were several years behind their peers in North America and Europe.
71. The primary challenge for some countries may be fixing underlying pre-COVID-19 gaps; for others, it may be addressing new gaps.
72. Actions taken now to support students in catching up could help avoid a global economic loss of $1.6 trillion per year by 2040.

**https://www.mckinsey.com/industries/education/our-insights/covid-19-and-education-the-lingering-effects-of-unfinished-learning (2021)** (image alt text)

73. By the end of the 2020–21 school year, students were on average five months behind in math and four months behind in reading.
74. The initial shock was especially severe in math, with students learning little, if anything, during the initial spring shutdowns.
75. The initial shock was less severe in reading, but losses continued to build up over the 2020–21 school year.
76. Unfinished learning through the pandemic exacerbates historical inequities, especially for Black students.
77. Parents reported increases in mental health conditions and concerning behaviors in their children.
78. Absenteeism among students in eighth through 12th grade increased significantly during the pandemic.
79. The economic gap caused by pandemic-related unfinished learning adds to existing racial achievement gaps in the United States.

**https://www.mckinsey.com/industries/public-sector/our-insights/defining-the-skills-citizens-will-need-in-the-future-world-of-work (2021)** (image alt text)

80. Respondents’ proficiency was lowest in two skill groups in the digital category—‘software use and development’ and ‘understanding digital systems.’
81. Proficiency in certain DELTAs is not necessarily linked to education.
82. We ranked the top three DELTAs in which proficiency predicts better outcomes for employment, high income, and job satisfaction.

**https://www.mckinsey.com/industries/education/our-insights/how-technology-is-shaping-learning-in-higher-education (2022, exhibit 1)** (image alt text)

83. Higher-education institutions have leveraged technology to improve aspects of the learning experience during the pandemic.

**https://www.mckinsey.com/capabilities/quantumblack/our-insights/the-state-of-ai (2025 web version)** (image alt text)

84. Organizations across industries have begun to use gen AI in marketing and sales, though other uses vary by industry.

**https://www.mckinsey.com/industries/consumer-packaged-goods/our-insights/true-gen-generation-z-and-its-implications-for-companies (2018, outside the 2020–2025 window; listed for reference, excluded from the counts)** (image alt text)

85. Today’s young people differ from yesterday’s.
86. Gen Zers want less confrontation and more dialogue.
87. Gen Zers live pragmatically; they are realistic.

---

## (b) Corpus contamination check: `slide_copy_corpus.md`

### b1. Sample of 20, checked against the cited source

| # | Corpus row | String | Source checked | Result |
|---|---|---|---|---|
| 1 | A1 | Widescreen iPod with touch controls | Gallo PDF, transcript table | Verbatim (wraps over two lines in the PDF) |
| 2 | A3 | Breakthrough Internet communicator | Gallo PDF | Verbatim (wraps over two lines) |
| 3 | A4 | Smartphone / Not so smart. Not so easy to use. | Gallo PDF | Verbatim |
| 4 | A7 | Who wants a stylus? | Gallo PDF | Verbatim |
| 5 | A11 | How did we fit a Mac in here? | Gallo PDF | Verbatim (wraps) |
| 6 | A19 | GarageBand. A major new pro music tool. | Gallo PDF | Verbatim |
| 7 | A25 | Power. It's in the Air. | archived macbook-air page, 2020 | Verbatim |
| 8 | A26 | Small chip. Giant leap. | same | Verbatim |
| 9 | A27 | Devours tasks. Sips battery. | same | Verbatim |
| 10 | A32 | No fan. / No noise. / Just Air. | same | Verbatim |
| 11 | A51 | Oh. So. Pro. | archived iphone-13-pro page | Verbatim |
| 12 | A53 | More zoom? Boom. | same | Verbatim (split across lines) |
| 13 | A57 | Pro. Beyond. | archived iphone-14-pro page | Verbatim (split across lines) |
| 14 | A61 | 24. Breathtaking. Frames. Per. Second. | same | Verbatim |
| 15 | A63 | Titanium. So strong. So light. So Pro. | archived iphone-15-pro page | Verbatim |
| 16 | A74 | iOS 18. Customize. Stylize. Mesmerize. | archived iphone-16-pro page | Verbatim |
| 17 | A81 | Any more pro and it would need an agent. | archived iphone-17-pro page | Verbatim |
| 18 | A93 | More pixels than a 4K TV. For each eye. | archived apple-vision-pro page | Verbatim |
| 19 | B9 | Only 1 percent of C-suite respondents describe their gen AI rollouts as mature. | Superagency PDF | Verbatim |
| 20 | B2-3 | Four trends are increasing pressure on USPS | USPS/McKinsey 2010 deck PDF | Verbatim |

**Result: 20 of 20 verbatim, 0 paraphrased, 0 unverifiable.** I then extended the check: all 47 product-page strings from the 8 pages I downloaded matched, and all 61 McKinsey titles matched. I found no invented or paraphrased quote.

### b2. The corpus is accurate but skewed, and the skew explains the AI sound

The quotes are real. What is wrong is the mix of sources and one false assumption.

1. **None of the Apple "slide" strings come from a 2019 to 2025 keynote.** Of the 107 Apple strings, 79 (74%) are apple.com product-page headlines (`PAGE`), 9 are press-release headlines (`NEWS`), and the 19 real slide strings (`SLIDE`) all come from Jobs keynotes between 2003 and 2008, by way of a 2010 book.
2. **The corpus says "these pages reuse the keynote's slide language". The frames show they don't.** Here is one fact in three registers, all from September 2025:
   - Keynote slide: "4x / More resistant to cracks"
   - Speaker: "It is four times more resistant to cracks than our previous back glass."
   - iPhone 17 Pro page: "Protects the back of iPhone 17 Pro, making it 4x more resistant to cracks." The same page's headline is "A big zoom forward."

   I sampled 719 frames of that keynote and found no pun, no "X. Y. Z." triad and no "Not X." line. Product-page wordplay ("Oh. So. Pro.", "More zoom? Boom.", "Scary fast.") is web copy.
3. **The corpus's own pattern note pushed toward periods.** It says "58 of 98 Apple slide/page strings end in a period, including two-word fragments". That figure comes from product pages. On the 82 verified keynote slides, **1** ends in a period, and that one is the "Shot on iPhone. Edited on Mac." end card.
4. **The skill file then cites its own output as the model.** The "Sound natural first" section in `~/.claude/skills/slide-copy/SKILL.md` gives "Proven means shown. Not clicked." and "Plux proposes. Code checks. You decide." as examples. Those are v2 titles, not Apple lines. The loop ran from product-page pentameter to the rule to the titles and back into the rule.

---

## (c) Counted analysis

Word counts ignore line breaks and brackets. "Multi-beat" means two or more period-ended sentences or fragments in one title. "Triad" means three or more period-ended beats of four words or fewer. "Two-beat" means exactly two period-ended beats of five words or fewer each. "Not X." means a beat that starts with "Not" or "No" in a multi-beat line. The script and data are in `/tmp/ttl_scripts/` (`analyze.py`, `data.py`).

| Measure | Apple keynote slides (n=82) | apple.com headlines (n=47) | McKinsey titles (n=84) | Our v2 titles (n=16) | Our v1 titles (n=15) |
|---|---|---|---|---|---|
| Median words (IQR) | **4** (2 to 7) | 6 (4 to 9) | **17** (12 to 19) | 8 (6 to 9) | 12 (11 to 17) |
| Range | 1 to 21 (long ones are spec lists) | 2 to 15 | 7 to 23 | 4 to 14 | 6 to 19 |
| Ends in a period | **1 (1%)** | 32 (68%) | 76 (90%) | 16 (100%) | 15 (100%) |
| Multi-beat | 2 (2%) | 22 (47%) | **0** | **9 (56%)** | 3 (20%) |
| "X. Y. Z." triad | **0** | 7 (15%) | **0** | **3 (19%)** | 0 |
| "Not X." reversal | **0** | 1 ("No fan. No noise. Just Air.") | **0** | 1 | 0 |
| Clipped two-beat | 1 (end card) | 11 (23%) | 0 | 3, plus 2 near-misses | 0 |
| Contains a number | 25 (30%) | 25 (53%) | 29 (35%) | 5 (31%) | 9 (60%) |
| Second person ("you/your") | **0** | 1 | **0** | **5 (31%)** | 3 (20%) |

**Form of the 82 keynote slides:** 62 noun-phrase labels (76%), 18 number-plus-caption blocks (22%), 1 two-fragment end card, 1 quoted sentence (the Jobs design quote on a black card). **None is a claim sentence written by Apple.** Verb phrases appear only as feature labels or list items ("Record studio-quality vocals", "Write code / Write tests ...", "Easier to use / Better security / Saves space"). 18 slides are stacked lists of three or more lines. 45 slides are a single line, with a median of 3 words.

**Narration, for contrast:** "you" or "your" appears in 523 of 1,668 caption lines at WWDC25 (31%) and 158 of 1,066 at SEP25 (15%). Across 2,734 caption lines there are no "Not X." reversals. Second person is how Apple speaks, not what it puts on screen.

**McKinsey form:** 82 of 84 have a finite verb in the main clause. The two noun-phrase headings ("Economic Impact of the COVID-19 Global Learning Crisis", "Eight Learning Technologies That Are Enabling Change") both come from one co-branded report. 38 open with the population measured ("Respondents", "Employees", "Students", "Organizations", "High performers" and so on). 14 carry their three items as a comma list inside one sentence ("...namely cybersecurity risks, inaccuracies, and data leaks."). 13 hedge with "could", "may" or "probably". 3 use "we" or "our" ("We used UNESCO data to measure educational disruption across the globe."). 21 are 12 words or fewer, so short McKinsey titles do exist: "Loss of learning leads to loss of earning." (8), "Regional averages hide significant variation by country." (7), "Employees long for more support and training on gen AI." (10).

**Verbs vs. nominal style:**
- Apple keynote is almost entirely nominal: 76% labels, and the rest are numbers with noun captions.
- McKinsey is almost entirely verbal, using report verbs: report, cite, expect, use, describe, trust, hide, leads to, has not yet delivered, are more likely than.
- v2 uses verbs, but metaphor verbs ("moves", "keeps up", "slips", "get by") or verbless clipped fragments ("Fast. Cheap.").

**Numbers:**
- Apple shows a number as the biggest thing on the slide, with a plain caption under it that names what is counted. Comparisons name what they beat: "vs. AirPods Pro 2", "Larger than the previous generation".
- McKinsey puts the number inside the sentence only when the number is the finding ("Only 1 percent of C-suite respondents describe their gen AI rollouts as mature.").

---

## (d) What LLM "Apple-style" copy gets wrong

| # | LLM-Apple habit | Our example (v2) | What the real thing does | Real example (source) |
|---|---|---|---|---|
| 1 | Chops one thought into period beats | "One plan. It moves when you prove something." | Keynote: one label, no period (1 of 82 slides ends in a period). McKinsey: one sentence, one period (0 of 84 multi-beat). | "Adaptive Power Mode" (SEP25 t3111); "Regional averages hide significant variation by country." (McKinsey, global learning crisis, 2022) |
| 2 | "X. Y. Z." triad as a title | "Plux proposes. Code checks. You decide." / "Fast. Cheap. Same answer every time." | Three items appear as stacked labels on the stage or as a comma list in one sentence. There are 0 period triads in 82 keynote slides and 0 in 84 McKinsey titles. | "Easier to use / Better security / Saves space" (SEP25 t3051); "Employees have concerns about gen AI—namely cybersecurity risks, inaccuracies, and data leaks." (Superagency, Ex. 8) |
| 3 | "Not X." reversal | "Proven means shown. Not clicked." | Never on a keynote slide (0/82) or a McKinsey title (0/84), and not in 2,734 caption lines either. The one real case is web copy. | "No fan. / No noise. / Just Air." (MacBook Air page, 2020) |
| 4 | Talks to the audience in the title | "Your marksheet says...", "Change anything.", "You check it." | 0 of 82 slides and 0 of 84 McKinsey titles use "you". The speaker says "you" (31% of WWDC25 caption lines). | Slide "Call Screening"; speaker: "Call Screening helps you quickly gauge whether it's something important..." |
| 5 | Metaphor verbs | "It moves", "The plan keeps up", "Where Plux still slips", "They get by on" | Apple slides name the thing. McKinsey uses report verbs. | "Fastest CPU in any smartphone" (SEP25); "Respondents most often cite benefits from AI in innovation..." (State of AI 2025, Ex. 6) |
| 6 | Hides the number inside wordplay | "From 14% to 75% checked. In five days." | The number is the largest thing on screen, with a caption that says what it counts. | "1.3 billion / Adults worldwide impacted by hypertension" (SEP25 t1171); "Only 1 percent of C-suite respondents describe their gen AI rollouts as mature." |
| 7 | Uses product-page puns as the model | v2's two-word rhythms copy "Small chip. Giant leap." | Puns live on apple.com. The 719 sampled SEP25 frames had none. | Page: "Pro. Beyond." / Keynote: "Pro camera" |
| 8 | Splits the difference on length | v2 median 8 words | Real titles take one side. Labels run 2 to 4 words; McKinsey takeaways run 12 to 19. At 8 words, v2 is too long to be a label and too clipped to be a sentence. | "Workout Buddy" (2 words) vs. "High performers are much more likely than others are to have taken AI agents to the scaling phase." (18) |
| 9 | Praise and drama words in the title | "North star:", "Same answer every time." | Praise words are spoken, never shown: "whopping", "amazing", "groundbreaking" and "precious" are all in the narration and none reach the slide. | Speaker: "a whopping 40% better sustained performance"; slide: "40% / Better sustained performance" |
| 10 | Labels without a takeaway | "Where Plux still slips." / "Built on your institute's own courses." | Apple's labels work because the speaker supplies the claim. In a judged deck read without the speaker, a McKinsey sentence is needed so the titles read in order tell the story. | USPS deck: "Recent losses are forecast to grow without changes" (2010, structure only) |

---

## (e) The 17 titles

**The mix.** The **title** is a McKinsey takeaway: one sentence, plain report verb, no "you", one period, usually 8 to 17 words. The **stage** under it is Apple: a noun label, stacked labels, or a big number with a plain caption, and no period. Numbers move to the stage unless the number is the finding. Read top to bottom, the recommended titles tell the story on their own.

Applied: the coordinator's updates (no dates, no version labels or source lines, new slide 9 data, slide 6 and 12 scope, and mastery figures on 10 and 11 that may change). Slide 1 had no title supplied, so row 1 is a suggestion for the cover.

| # | Recommended title | Alternate | Borrows structure from (verbatim + URL) | Why |
|---|---|---|---|---|
| 1 | **Plux** (caption: "A study plan built on the institute's own courses") | Plux / Study planning for the institute | Apple label: "Apple Intelligence" (WWDC25, https://developer.apple.com/videos/play/wwdc2025/101/) | A cover is a name. Apple opens sections with the name alone and lets the speaker say what it is. |
| 2 | **Each of these students wants something their branch doesn't teach.** Stage: "Mechanical → software / Economics → quant / CS → a company" | A Mechanical student wants software, an Economics student wants quant, and a CS student wants to found a company. | McKinsey: "Employees long for more support and training on gen AI." (Superagency, Ex. 3, https://www.mckinsey.com/~/media/mckinsey/business%20functions/quantumblack/our%20insights/superagency%20in%20the%20workplace%20empowering%20people%20to%20unlock%20ais%20full%20potential%20at%20work/superagency-in-the-workplace-empowering-people-to-unlock-ais-full-potential-v4.pdf). Stage: WWDC25 "Experiences / Enterprise / Accessories / Content". | It names the population and what it wants. The three personas move to stacked labels, which is where Apple puts a triad. The alternate keeps v1's three-part claim as one comma sentence rather than three period beats. |
| 3 | **Two in three students dropped a study plan.** Stage: "64 of 92 / Students who dropped a study plan" | Most students we surveyed dropped a study plan. | McKinsey: "Half of business leaders believe the development and release of gen AI tools is too slow in their organizations." (Superagency, Ex. 6, URL as row 2). Stage: "1.3 billion / Adults worldwide impacted by hypertension" (SEP25, https://www.apple.com/apple-events/). | The share is the finding, so it opens the sentence, McKinsey style. "Last semester" is removed under the no-dates rule. The raw count goes on the stage, Apple style. |
| 4 | **Students patch plans together from AI chat, YouTube and seniors' notes; none of it knows the institute.** | Students patch plans together from AI chat, YouTube and seniors' notes. | McKinsey semicolon: "Generative AI could have the biggest impact on activities in high-wage jobs; previously, automation's impact was highest in lower-middle-income quintiles." (Economic potential of gen AI, Ex. 13, https://www.mckinsey.com/capabilities/mckinsey-digital/our-insights/the-economic-potential-of-generative-ai-the-next-productivity-frontier) | The three tools are a comma list inside the sentence, not three beats. The semicolon carries the "so what" without a second period. |
| 5 | **Marksheets show what students studied, but nobody checks what they know.** | Your marksheet says what you studied. Nobody checks what you know. (the user's line, kept as the spoken version) | McKinsey: "Companies' gen AI spend does not match the economic potential in their industries." (Superagency, Ex. 12) and "Proficiency in certain DELTAs is not necessarily linked to education." (https://www.mckinsey.com/industries/public-sector/our-insights/defining-the-skills-citizens-will-need-in-the-future-world-of-work) | Same claim, in third person and one sentence. The gap between record and reality is a classic McKinsey "does not match" title. The user liked the "you" version. It is a good line to say aloud, but no verified slide in either tradition puts "you" on screen. |
| 6 | **Plux keeps one plan and updates it when answers, goals or study time change.** Stage: "Answers / Goal changes / Lost study time" | One plan that changes when a student answers, changes a goal or loses study time. | McKinsey: "High performers set innovation or growth objectives for AI efforts, in addition to efficiency goals." (State of AI 2025, Ex. 10, https://www.mckinsey.com/~/media/mckinsey/business%20functions/quantumblack/our%20insights/the%20state%20of%20ai/november%202025/the-state-of-ai-in-2025.pdf). Stage: SEP25 "Easier to use / Better security / Saves space". | This covers all three triggers the teammate listed. **On "One plan. It moves as you learn.":** it is a two-beat fragment (1 of 82 keynote slides, 0 of 84 McKinsey titles, 11 of 47 product-page headlines), it uses "you", "moves" is a metaphor verb, and "as you learn" leaves out goal changes and lost time. It reads as web copy and says less than the slide shows. It would work as something the speaker says, not as the title. |
| 7 | **Plux starts from the student's real transcript, and the student confirms it.** Stage: "Reads the page images / Copies only what's printed / Matches each row to the catalogue / Student confirms / File never stored" | Onboarding starts from the student's real transcript. | Stage: WWDC25 "Write code / Write tests / Write documentation / Iterate on design / Fix errors" (t5291). Title: McKinsey "Organizations are increasingly using AI in multiple functions." (State of AI, URL as row 6) | v2's "Upload your transcript. Plux reads it. You check it." is a period triad (0 real instances). The process steps belong in Apple's stacked verb labels. The title keeps the two facts that matter: it starts from a real document and a person confirms it. |
| 8 | **Every recommendation traces back to the institute's own courses.** Stage: "4,577 / Skills" and "88,578 / Links" | Plux is built on the institute's own courses. | McKinsey sentence form as row 6. Stage: WWDC24 "1.5 million / Compatible apps" (https://developer.apple.com/videos/play/wwdc2024/101/) | This is v1 with the numbers moved to the stage, exactly how Apple shows a count. "Your institute's" becomes "the institute's", per the constraint and the no-"you" pattern. |
| 9 | **99% of answer keys pass an independent check.** Stage: "99.0% / Keys that pass an independent check (16,973 of 17,147)", then "99.5% / Blind solvers agree with the key (of 2,461 solved)", "96.9% / Past-paper keys verified", "5,992 / Keys read by a person" | Nearly every answer key passes an independent check. | McKinsey: "Only 1 percent of C-suite respondents describe their gen AI rollouts as mature." (Superagency, Ex. 11). Stage: SEP25 "4x / More resistant to cracks" | The number is the finding, so it leads the title. 99.0% is written as 99% in speech, with the exact figure on stage. The supporting figures are separate Apple number blocks, not a run-on sentence. The retired "14% to 75%" story is gone. |
| 10 | **A skill counts as proven only after a fresh, unaided check.** | Plux marks a skill proven only when the student passes a fresh check without help. | McKinsey: "Generative AI could contribute to productivity growth if labor hours can be redeployed effectively." (Economic potential, Ex. 15). A conditional rule in one sentence. | This is v1 without the figures, so it survives the evidence pass. The comparison (proof vs. "completed") can sit on the stage once the numbers are final. Avoids the "Not clicked." reversal. |
| 11 | **We replaced our own first ideas after testing them on real students.** | Testing on real students changed three of our first ideas. (use only if the count of three survives the evidence pass) | McKinsey first person: "We used UNESCO data to measure educational disruption across the globe." (https://www.mckinsey.com/industries/education/our-insights/how-covid-19-caused-a-global-learning-crisis) | "We" plus a plain verb is real McKinsey. The title doesn't depend on any figure. v2's "threw out" was a little theatrical. "Replaced" is the plain verb and is closer to v1. |
| 12 | **Every plan follows every institute rule, then splits the week's remaining time between coursework and the student's goal.** Stage: "169 of 169 / Plans pass the verifier", then a two-step label "Semester: courses fit the rules / Week: time left split between coursework and goal" | Every plan obeys every institute rule. | McKinsey two-part finding: "Respondents' organizations have begun reskilling employees due to AI use, and respondents expect increased reskilling in the next three years." (State of AI web, https://www.mckinsey.com/capabilities/quantumblack/our-insights/the-state-of-ai). Stage: SEP25 "56% / Larger than the previous generation" | The slide now covers two steps, so the title names both in one sentence. At 17 words it sits at the McKinsey median. If that's too long to say, use the alternate and let the stage carry the weekly split. |
| 13 | **Across Adobe's 8 test cases, the plan changed 21 times and refused the 3 it should have.** Stage: "21 / Changes" and "3 of 3 / Correct refusals" | The plan changed 21 times in Adobe's 8 test cases and refused the 3 it should have. | McKinsey: "By the end of the 2020–21 school year, students were on average five months behind in math and four months behind in reading." (https://www.mckinsey.com/industries/education/our-insights/covid-19-and-education-the-lingering-effects-of-unfinished-learning). A scope phrase, then two counts in one sentence. | This is v1 as written. It is already a sound McKinsey title with numbers that carry the finding. v2's "Change anything. The plan keeps up." made a broader claim than 8 test cases support. |
| 14 | **The agent proposes, code checks, and the student decides.** Stage: "Agent proposes / Code checks / Student decides" | Code checks every plan before the student decides. | McKinsey comma list: "Respondents most often cite benefits from AI in innovation, employee and customer satisfaction, and competitive differentiation." (State of AI 2025, Ex. 6). Stage: SEP25 stacked triad. | Same three roles as v2, but in one sentence with commas, not three period beats. The stacked version goes on the stage, where Apple puts triads. |
| 15 | **Plux runs on one laptop, costs half a cent a turn, and gives the same plan every time.** Stage: "$0.0052 / Per turn" | Plux runs on one laptop for half a cent a turn. | McKinsey comma list as row 14. Stage: SEP25 "50% charge in 20 minutes" / "2x / Faster charge" | v2's "Fast. Cheap. Same answer every time." is a period triad, and "Fast" is not backed by any number on this slide. v1's facts are kept. The exact cost moves to the stage. |
| 16 | **Three things Plux still gets wrong, and what we do about each.** | Plux still gets three things wrong. | Apple chart label: "Highest-rated original programs" (WWDC25 t156). McKinsey section heading: "Closing perspective" (USPS 2010 deck, structure only, https://about.usps.com/future-postal-service/mckinsey-march-2nd-presentation2.pdf) | A list slide can take a noun-phrase heading, as Apple's chart titles do. "Slips" (v2) was a metaphor verb. v1 is plain and says what the slide holds. |
| 17 | Kicker "North star", then title: **Every student knows their next step and can prove they're getting there.** | Every student knows the next step and can prove it. | McKinsey closing in the USPS deck: kicker "Closing perspective" above a full sentence (URL as row 16). Apple's one allowed two-beat is the closing card: "Shot on iPhone. Edited on Mac." (WWDC25 t5531, SEP25 t4294) | "North star:" moves out of the title into a small kicker, as McKinsey separates the tag from the sentence. If the team wants one punchy two-beat anywhere, the close is the only place real Apple uses one. |

**Read in order (recommended titles only):** Plux. / Each of these students wants something their branch doesn't teach. / Two in three students dropped a study plan. / Students patch plans together from AI chat, YouTube and seniors' notes; none of it knows the institute. / Marksheets show what students studied, but nobody checks what they know. / Plux keeps one plan and updates it when answers, goals or study time change. / Plux starts from the student's real transcript, and the student confirms it. / Every recommendation traces back to the institute's own courses. / 99% of answer keys pass an independent check. / A skill counts as proven only after a fresh, unaided check. / We replaced our own first ideas after testing them on real students. / Every plan follows every institute rule, then splits the week's remaining time between coursework and the student's goal. / Across Adobe's 8 test cases, the plan changed 21 times and refused the 3 it should have. / The agent proposes, code checks, and the student decides. / Plux runs on one laptop, costs half a cent a turn, and gives the same plan every time. / Three things Plux still gets wrong, and what we do about each. / Every student knows their next step and can prove they're getting there.

Recommended titles: 16 of the 17 are one sentence (or one name, on the cover) with one period. None uses "you". There is no "X. Y. Z." triad, no "Not X." line, no em dash, no hype word, and no she/her for Plux.

---

## (f) Rules to replace "Sound natural first" in `~/.claude/skills/slide-copy/SKILL.md`

(Proposed text only. The skill file was not edited.)

1. **The title is the takeaway, in one sentence.** Subject, plain verb, object, one period. Aim for 8 to 17 words in a presented deck, and go shorter where you can. McKinsey's median is 17; 21 of 84 verified titles are 12 words or fewer ("Loss of learning leads to loss of earning.").
2. **One period per title.** Don't chop a thought into beats. Verified keynote slides with two or more periods: 2 of 82. McKinsey: 0 of 84.
3. **No "X. Y. Z." triads and no "Not X." reversals in titles.** Neither appears on any verified keynote slide or McKinsey title. When there are three things, use a comma list inside the sentence ("...cybersecurity risks, inaccuracies, and data leaks.") or stack them as labels on the stage ("Easier to use / Better security / Saves space").
4. **Apple's voice goes on the stage, not in the title.** Stage text is a noun label (76% of keynote slides) or a big number with a plain caption (22%). It has no period and makes no claim sentence: "Adaptive Power Mode", "5 million / Nights of sleep data".
5. **Put the number on stage with a caption that says what it counts.** Use it in the title only when the number is the finding ("Only 1 percent of C-suite respondents describe their gen AI rollouts as mature."). Every comparison names what it beats ("vs. AirPods Pro 2", "than the previous generation").
6. **No "you" in titles.** Name the subject: students, every plan, Plux, the agent, we. 0 of 82 keynote slides and 0 of 84 McKinsey titles use "you". The speaker says it (31% of WWDC25 caption lines).
7. **Use plain report verbs:** dropped, use, read, check, pass, follow, change, refuse, replace. No metaphor verbs ("moves", "keeps up", "slips", "unlock").
8. **Praise belongs to the speaker, if anyone.** Apple says "whopping", "amazing" and "groundbreaking" aloud and never puts them on screen. No adjective on a slide should only be there to praise.
9. **Keep the qualifier that makes the claim true** ("most", "nearly", "up to", "in 8 test cases"). Apple sometimes drops "approximately" from its slides. A judged deck cannot.
10. **Product-page headlines are not slide models.** "Oh. So. Pro.", "Small chip. Giant leap." and "More zoom? Boom." are apple.com web copy. On the 82 verified keynote slides, 1 is a two-beat (the end card).
11. **One exception: the closing card may be a two-beat,** as in Apple's "Shot on iPhone. Edited on Mac." Use it at most once per deck.
12. **Check the deck by reading only the titles, in order.** They must tell the whole story without the slides (McKinsey horizontal logic). Then read each one aloud. If it sounds like a slogan, rewrite it as a sentence. If it sounds like an abstract, cut it to its subject, verb and object.
