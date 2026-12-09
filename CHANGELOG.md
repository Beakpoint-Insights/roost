# Changelog

## [1.7.0](https://github.com/Beakpoint-Insights/roost/compare/roost-v1.6.1...roost-v1.7.0) (2026-12-09)


### Features

* real-use prototype option, a hard-parts row for other writers and versions, tests first ([#191](https://github.com/Beakpoint-Insights/roost/issues/191)) ([af86fa7](https://github.com/Beakpoint-Insights/roost/commit/af86fa77fe944410f882b2fcb4e55c96d8b86991))

## [1.6.1](https://github.com/Beakpoint-Insights/roost/compare/roost-v1.6.0...roost-v1.6.1) (2026-12-06)


### Bug Fixes

* **#183:** ship the skill guard and post-compaction reload as plugin hooks ([#185](https://github.com/Beakpoint-Insights/roost/issues/185)) ([9a7a097](https://github.com/Beakpoint-Insights/roost/commit/9a7a0970723bc73826e859d5a526ac793b5bd92a))
* **#184:** ship the bare-ticket check as a plugin hook ([#188](https://github.com/Beakpoint-Insights/roost/issues/188)) ([7462cf7](https://github.com/Beakpoint-Insights/roost/commit/7462cf7f45c2b1c17bb544bfada35b386f37d421))
* **#186:** open every orchestrator reply and update with a standard status table ([#189](https://github.com/Beakpoint-Insights/roost/issues/189)) ([856532c](https://github.com/Beakpoint-Insights/roost/commit/856532cf21bd8b638ab91a6131d70e454a853adf))

## [1.6.0](https://github.com/Beakpoint-Insights/roost/compare/roost-v1.5.0...roost-v1.6.0) (2026-12-06)


### Features

* **#151:** size the job first, with a fast path for small jobs ([#168](https://github.com/Beakpoint-Insights/roost/issues/168)) ([cf34a81](https://github.com/Beakpoint-Insights/roost/commit/cf34a81c0c94eba1e1713de925ba4a08717e96d9))
* **#152:** look for an existing tool before designing any tooling ([#173](https://github.com/Beakpoint-Insights/roost/issues/173)) ([7528d0f](https://github.com/Beakpoint-Insights/roost/commit/7528d0febd33a498e4ca92a2e3144393df1abab2))
* **#153:** a time budget, and cut scope when it's exceeded ([#166](https://github.com/Beakpoint-Insights/roost/issues/166)) ([923f687](https://github.com/Beakpoint-Insights/roost/commit/923f68714b62f7a30f909fed4afb53ac09ac5681))
* **#154:** event-driven progress updates and a cheap heartbeat ([#170](https://github.com/Beakpoint-Insights/roost/issues/170)) ([fdf1324](https://github.com/Beakpoint-Insights/roost/commit/fdf1324283c93b562917d9ada3e815271264c7bb))
* **#155:** a fresh repo session for each slice ([#162](https://github.com/Beakpoint-Insights/roost/issues/162)) ([320eed1](https://github.com/Beakpoint-Insights/roost/commit/320eed1c8ce692f13e4362cdab7dd82ca4d54398))
* **#156:** judge screenshots in a subagent ([#172](https://github.com/Beakpoint-Insights/roost/issues/172)) ([36eee6a](https://github.com/Beakpoint-Insights/roost/commit/36eee6a11f33aae1eee3a1d274101b87429460a4))
* **#157:** one code review per slice, fixes proven by tests ([#167](https://github.com/Beakpoint-Insights/roost/issues/167)) ([82080f6](https://github.com/Beakpoint-Insights/roost/commit/82080f6fa0c50ca7889247f280f176777a59fd5c))
* **#158:** decide, log and review decisions at the end ([#164](https://github.com/Beakpoint-Insights/roost/issues/164)) ([4e27516](https://github.com/Beakpoint-Insights/roost/commit/4e2751681590e0cdb512b4cb4e17ed0bebd5e590))
* **#159:** the team's standing rules: ticket names with summaries, severities ([#165](https://github.com/Beakpoint-Insights/roost/issues/165)) ([fdde2fc](https://github.com/Beakpoint-Insights/roost/commit/fdde2fc4d5a1ca78b278a4ad4dcd95e6c0d78b91))


### Bug Fixes

* **#160:** review-epic findings ([#180](https://github.com/Beakpoint-Insights/roost/issues/180)) ([141ae09](https://github.com/Beakpoint-Insights/roost/commit/141ae099da5a08f96e6e0c00b749453c8536048e))
* **#171:** status questions reach run-slice ([#174](https://github.com/Beakpoint-Insights/roost/issues/174)) ([b92107d](https://github.com/Beakpoint-Insights/roost/commit/b92107d71c61ff501ef99a18567e395cf1e2a47a))

## [1.5.0](https://github.com/Beakpoint-Insights/roost/compare/roost-v1.4.0...roost-v1.5.0) (2026-11-17)


### Features

* **#138:** verify a story's scenarios in the repo ([#143](https://github.com/Beakpoint-Insights/roost/issues/143)) ([fe66554](https://github.com/Beakpoint-Insights/roost/commit/fe66554167a9d14d370428ff032c7164e3d30784))
* **#139:** write scenarios before and after the code ([#145](https://github.com/Beakpoint-Insights/roost/issues/145)) ([74de31f](https://github.com/Beakpoint-Insights/roost/commit/74de31f96d92d15f1fe593364ccea143e989af14))
* **#140:** manual scenarios ([#146](https://github.com/Beakpoint-Insights/roost/issues/146)) ([1c715bd](https://github.com/Beakpoint-Insights/roost/commit/1c715bd15a5367937bb6fce90ed492d17ed42a1c))
* **#141:** offer Gherkin files in the repo in setup ([#147](https://github.com/Beakpoint-Insights/roost/issues/147)) ([5474008](https://github.com/Beakpoint-Insights/roost/commit/5474008d1862eac59fcaa4b909ce60f4f893092b))

## [1.4.0](https://github.com/Beakpoint-Insights/roost/compare/roost-v1.3.1...roost-v1.4.0) (2026-11-02)


### Features

* **#111:** retro on one session ([#119](https://github.com/Beakpoint-Insights/roost/issues/119)) ([a30f018](https://github.com/Beakpoint-Insights/roost/commit/a30f018a33500d7069c2b58148eb08137a4d686b))


### Bug Fixes

* **#111:** retro survives bad records and checks drafts before filing ([#133](https://github.com/Beakpoint-Insights/roost/issues/133)) ([20ab305](https://github.com/Beakpoint-Insights/roost/commit/20ab30503a67831ad832c465953876fc5a673cd0))

## [1.3.1](https://github.com/Beakpoint-Insights/roost/compare/roost-v1.3.0...roost-v1.3.1) (2026-10-28)


### Bug Fixes

* **#101:** no "already announced" line for a post that covers only part of a feature ([#102](https://github.com/Beakpoint-Insights/roost/issues/102)) ([9770e89](https://github.com/Beakpoint-Insights/roost/commit/9770e89cb9f1600df137c3ad91af197792051a38))

## [1.3.0](https://github.com/Beakpoint-Insights/roost/compare/roost-v1.2.0...roost-v1.3.0) (2026-10-28)


### Features

* **#60:** release notes for one epic, dated by production ([#71](https://github.com/Beakpoint-Insights/roost/issues/71)) ([e9b7c4f](https://github.com/Beakpoint-Insights/roost/commit/e9b7c4f28b6d340f7772229d5b83e6e1b579df03))
* **#61:** hold what customers can't use yet, and skip what's announced ([#74](https://github.com/Beakpoint-Insights/roost/issues/74)) ([47c5175](https://github.com/Beakpoint-Insights/roost/commit/47c5175127eb24fe77feb229669a69999ff64ab4))
* **#62:** release notes in the team's own voice ([#76](https://github.com/Beakpoint-Insights/roost/issues/76)) ([026f562](https://github.com/Beakpoint-Insights/roost/commit/026f56272ada946b0636ab263f30c10de0fbb3b8))
* **#63:** catch up on release notes since a date ([#86](https://github.com/Beakpoint-Insights/roost/issues/86)) ([fe7bbe6](https://github.com/Beakpoint-Insights/roost/commit/fe7bbe6a467d1aa3588d746f2d62dc1f08692b73))
* **#72:** date production with a tested script, and run evals only when asked ([#79](https://github.com/Beakpoint-Insights/roost/issues/79)) ([599bb58](https://github.com/Beakpoint-Insights/roost/commit/599bb58c8540a98ae4f0dd34a7a06976bb619425))


### Bug Fixes

* **#56:** whole-epic review fixes for release notes ([#98](https://github.com/Beakpoint-Insights/roost/issues/98)) ([6011678](https://github.com/Beakpoint-Insights/roost/commit/601167882505e90a93dde2da51073fdc0cc9119c))
* **#72:** production date reads re-runs and nested tags, and skips reused branches ([#85](https://github.com/Beakpoint-Insights/roost/issues/85)) ([e72091c](https://github.com/Beakpoint-Insights/roost/commit/e72091cb9757e709e13ab0297b1b818af76679c4))

## [1.2.0](https://github.com/Beakpoint-Insights/roost/compare/roost-v1.1.1...roost-v1.2.0) (2026-10-26)


### Features

* roost for GitHub-only teams: GitHub Issues, eval cases, plain PRs, optional sections ([#52](https://github.com/Beakpoint-Insights/roost/issues/52)) ([505a1da](https://github.com/Beakpoint-Insights/roost/commit/505a1dac331aac41457defd9cc2f6e40d5f3b384))

## [1.1.1](https://github.com/Beakpoint-Insights/roost/compare/roost-v1.1.0...roost-v1.1.1) (2026-10-26)


### Bug Fixes

* steadier evals: a Sonnet judge, clearer rubrics, and no 'usually' answers ([#51](https://github.com/Beakpoint-Insights/roost/issues/51)) ([b78c131](https://github.com/Beakpoint-Insights/roost/commit/b78c131ad37e05df9960e49597ed9a4a77fc10ad))


### Documentation

* add community files, issue templates, a requirements list and pinned Actions ([#44](https://github.com/Beakpoint-Insights/roost/issues/44)) ([93e24f1](https://github.com/Beakpoint-Insights/roost/commit/93e24f18a91af7483f7355f0973b73daedfc934c))
* open the README with what roost is and why to pick it ([#42](https://github.com/Beakpoint-Insights/roost/issues/42)) ([2896dbe](https://github.com/Beakpoint-Insights/roost/commit/2896dbe249bf81df27ffc731d3fc25f24b61f370))

## [1.1.0](https://github.com/Beakpoint-Insights/roost/compare/roost-v1.0.0...roost-v1.1.0) (2026-10-26)


### Features

* say which roost each session runs, and how to try a checkout first ([#28](https://github.com/Beakpoint-Insights/roost/issues/28)) ([c517de3](https://github.com/Beakpoint-Insights/roost/commit/c517de34495875314e3f99dccc69c65ea536911d))
* several teams' configs on one machine ([#29](https://github.com/Beakpoint-Insights/roost/issues/29)) ([dec76bc](https://github.com/Beakpoint-Insights/roost/commit/dec76bc05f9bff4032ef54d9bba189f47ad849ff))


### Bug Fixes

* reliable evals, run on every PR ([#27](https://github.com/Beakpoint-Insights/roost/issues/27)) ([8cbba28](https://github.com/Beakpoint-Insights/roost/commit/8cbba288a4bb85a533888b2d4bfdbdc09924b272))

## 1.0.0 (2026-10-26)

The first public release of roost: Claude Code skills that take a product idea to a release, configured for a team by one config file. See the README for the skills and how to set them up.
