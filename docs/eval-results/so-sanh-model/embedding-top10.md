kho: 1537 phim | 40 câu hỏi

| Model | Recall@100 | Recall@10 | nDCG@10 | tâm trạng R@100 | giống phim (text) R@100 | giống phim (vector phim gốc) R@100 | có filter R@100 | tên Việt (text) R@100 | ms/câu hỏi |
|---|---|---|---|---|---|---|---|---|---|
| gemini-embedding-001 | 0.904 | 0.491 | 0.479 | 0.944 | 0.899 | 0.988 | 0.927 | 0.667 | 91 |
| text-embedding-3-large | 0.836 | 0.390 | 0.400 | 0.888 | 0.826 | 0.903 | 0.844 | 0.583 | 86 |
| bge-m3 | 0.665 | 0.300 | 0.313 | 0.819 | 0.226 | 0.781 | 0.844 | 0.417 | 122 |

**mood-01: "phim buồn, chậm, ám ảnh về tình mẹ con và thời gian"** (✓ = có trong đáp án)

| # | gemini-embedding-001 | text-embedding-3-large | bge-m3 |
|---|---|---|---|
| 1 | Goodbye Mother (2019) | Goodbye Mother (2019) | Mother (2009) |
| 2 | Boyhood (2014) | Mother (2009) | mother! (2017) |
| 3 | Mother (2009) | mother! (2017) | Goodbye Mother (2019) |
| 4 | Inside the Yellow Cocoon Shell (2023) | Mama (2013) | Mama (2013) |
| 5 | The Boy and the Heron (2023) | When the Tenth Month Comes (1984) | The Babadook (2014) |
| 6 | ✓ The Father (2020) | Boyhood (2014) | A Tale of Two Sisters (2003) |
| 7 | About Time (2013) | The Little Girl of Hanoi (1974) | Children of the Mist (2022) |
| 8 | Past Lives (2023) | Mai (2024) | Lion (2016) |
| 9 | Room (2015) | Children of the Mist (2022) | Searching (2018) |
| 10 | Roma (2018) | The Babadook (2014) | ✓ The Father (2020) |

**mood-03: "phim nhẹ nhàng chữa lành, xem cuối tuần cho thư giãn"** (✓ = có trong đáp án)

| # | gemini-embedding-001 | text-embedding-3-large | bge-m3 |
|---|---|---|---|
| 1 | ✓ Perfect Days (2023) | Freaky Friday (2003) | ✓ Perfect Days (2023) |
| 2 | Collateral Beauty (2016) | Silver Linings Playbook (2012) | A Cure for Wellness (2017) |
| 3 | Wonder (2017) | Collateral Beauty (2016) | Ponyo (2008) |
| 4 | ✓ Amélie (2001) | The Unseen River (2020) | Collateral Beauty (2016) |
| 5 | The Perks of Being a Wallflower (2012) | Nostalgia for the Countryside (1997) | The Darjeeling Limited (2007) |
| 6 | Owl and the Sparrow (2008) | 50/50 (2011) | Love & Other Drugs (2010) |
| 7 | Kiki's Delivery Service (1989) | ✓ Amélie (2001) | Bad Moms (2016) |
| 8 | My Neighbor Totoro (1988) | Owl and the Sparrow (2008) | Freaky Friday (2003) |
| 9 | Inside the Yellow Cocoon Shell (2023) | Goodbye Mother (2019) | ✓ Amélie (2001) |
| 10 | He's Just Not That Into You (2009) | The Notebook (2004) | Silver Linings Playbook (2012) |

**sim-03: "phim giống Parasite"** (✓ = có trong đáp án)

| # | gemini-embedding-001 | text-embedding-3-large | bge-m3 |
|---|---|---|---|
| 1 | The Platform (2019) | The Host (2013) | Alien (1979) |
| 2 | Shoplifters (2018) | District 9 (2009) | Coherence (2014) |
| 3 | Triangle of Sadness (2022) | The Platform (2019) | Paranormal Activity (2009) |
| 4 | The Host (2013) | The Purge (2013) | It Follows (2015) |
| 5 | Enemy (2014) | The Invisible Man (2020) | Alien: Covenant (2017) |
| 6 | ✓ Burning (2018) | Enemy (2014) | Sinister (2012) |
| 7 | Sister Sister 2 (2023) | 10 Cloverfield Lane (2016) | Prey (2022) |
| 8 | Bad Blood (2023) | Hereditary (2018) | The Babysitter (2017) |
| 9 | Roma (2018) | The Island (2005) | The Prestige (2006) |
| 10 | Blood Moon Party (2020) | Prey (2022) | The Substance (2024) |

**flt-03: "phim khoa học viễn tưởng từ 2020 trở lại đây, không kinh dị"** (✓ = có trong đáp án)

| # | gemini-embedding-001 | text-embedding-3-large | bge-m3 |
|---|---|---|---|
| 1 | Project Hail Mary (2026) | The Tomorrow War (2021) | ✓ Tenet (2020) |
| 2 | ✓ The Creator (2023) | Project Hail Mary (2026) | Sonic the Hedgehog (2020) |
| 3 | ✓ Tenet (2020) | ✓ The Creator (2023) | Greenland (2020) |
| 4 | Palm Springs (2020) | Eternals (2021) | Finch (2021) |
| 5 | Mickey 17 (2025) | ✓ Tenet (2020) | Lightyear (2022) |
| 6 | Finch (2021) | Bloodshot (2020) | Project Hail Mary (2026) |
| 7 | The Tomorrow War (2021) | Morbius (2022) | The Matrix Resurrections (2021) |
| 8 | Poor Things (2023) | The Matrix Resurrections (2021) | Space Jam: A New Legacy (2021) |
| 9 | Bloodshot (2020) | The Adam Project (2022) | Bloodshot (2020) |
| 10 | The Adam Project (2022) | Palm Springs (2020) | ✓ Dune (2021) |

**vi-02: "phim giống Ký sinh trùng"** (✓ = có trong đáp án)

| # | gemini-embedding-001 | text-embedding-3-large | bge-m3 |
|---|---|---|---|
| 1 | Triangle of Sadness (2022) | Contagion (2011) | Contagion (2011) |
| 2 | The Host (2013) | The Fly (1986) | 28 Days Later (2002) |
| 3 | Shoplifters (2018) | District 9 (2009) | Resident Evil (2002) |
| 4 | The Platform (2019) | Children of Men (2006) | 28 Weeks Later (2007) |
| 5 | Enemy (2014) | Cube (1998) | Cloverfield (2008) |
| 6 | Okja (2017) | The Host (2013) | Life (2017) |
| 7 | Bad Blood (2023) | 28 Days Later (2002) | Monsters, Inc. (2001) |
| 8 | ✓ Burning (2018) | The Island (2005) | Signs (2002) |
| 9 | Oldboy (2003) | 10 Cloverfield Lane (2016) | Transcendence (2014) |
| 10 | Mickey 17 (2025) | Annihilation (2018) | The Babysitter (2017) |
