# Steam Review Prediction — Veri Mimarisi

**Proje:** `steam-review-prediction`
**Hedef:** Bir oyunun "iyi karşılanıp karşılanmayacağını" (`positive / (positive + negative) >= 0.80`) **çıkış öncesi bilinebilen** özelliklerle tahmin etmek.
**Problem tipi:** Binary classification
**Veritabanı:** PostgreSQL 16 (Docker container: `steam-pg`, volume: `steam_pgdata`, port: 5432, db: `steam`)

---

## 1. Veri Kaynakları — Mevcut Durum

| Kaynak | Endpoint | Durum | Ne veriyor |
|---|---|---|---|
| **SteamSpy `all`** | `steamspy.com/api.php?request=all&page=N` | ✅ **Çekildi** (51 sayfa, ~47.000 oyun, `data/raw/`) | Temel oyun listesi + review sayıları + owners/ccu/fiyat |
| **SteamSpy `appdetails`** | `steamspy.com/api.php?request=appdetails&appid=X` | ❌ Çekilmedi | `tags`, `genre`, `languages` |
| **Steam Store API** | `store.steampowered.com/api/appdetails?appids=X` | ❌ Çekilmedi | `release_date`, `genres`, `categories`, `required_age`, `is_free`, `platforms` |

> **Kritik not:** Şu an elimizde **sadece SteamSpy `all` verisi** var. Bu endpoint `release_date`, `tags` ve `genre` alanlarını **döndürmüyor**. Şemadaki `games.release_date`, `genres`, `game_genres`, `tags`, `game_tags` tabloları bu veriyle **doldurulamaz**. Bunlar ikinci bir toplama turu gerektiriyor.

### Rate limit'ler (ikinci tur için)
- SteamSpy `all` → dakikada 1 istek
- SteamSpy `appdetails` → saniyede 1 istek → 26.432 oyun ≈ **7.5 saat**
- Steam Store API → 5 dakikada ~200 istek → 26.432 oyun ≈ **11 saat**

Bu yüzden ikinci tur, filtrelenmiş sete (50+ review olan 26.432 oyun) uygulanmalı, 47k'nın tamamına değil.

---

## 2. Tablo Mimarisi

### 2.1 `developers`
Geliştirici firmaların tekil listesi. Aynı geliştirici yüzlerce oyunda geçtiği için ayrı tabloda tutuluyor (normalizasyon).

| Kolon | Tip | Not |
|---|---|---|
| `developer_id` | `INT GENERATED ALWAYS AS IDENTITY PK` | Yapay anahtar |
| `developer_name` | `TEXT UNIQUE NOT NULL` | Dedup anahtarı |

**Kaynak:** SteamSpy `all` → `developer`
**Dikkat:** Alan bazen birden fazla geliştiriciyi virgülle ayırarak veriyor. Karar gerekiyor: (a) ilk geliştiriciyi al, (b) split edip çoklu ilişki kur. Şema şu an tek FK varsaydığı için (a) daha tutarlı — ama bu bir bilgi kaybı, README'ye yaz.

---

### 2.2 `publishers`
Yayıncı firmaların tekil listesi. Aynı mantık.

| Kolon | Tip | Not |
|---|---|---|
| `publisher_id` | `INT GENERATED ALWAYS AS IDENTITY PK` | |
| `publisher_name` | `TEXT UNIQUE NOT NULL` | |

**Kaynak:** SteamSpy `all` → `publisher`
**Not:** Indie oyunlarda `publisher == developer` çok yaygın. Bu bilgi tek başına bir feature (`is_self_published`).

---

### 2.3 `games` — Merkez tablo
Her satır bir oyun. Diğer tüm tablolar buraya bağlanıyor.

| Kolon | Tip | Kaynak | Not |
|---|---|---|---|
| `appid` | `INT PK` | SteamSpy `appid` | Steam'in doğal anahtarı, yapay id gereksiz |
| `name` | `TEXT NOT NULL` | SteamSpy `name` | |
| `developer_id` | `INT FK → developers` | SteamSpy `developer` | `ON DELETE CASCADE` |
| `publisher_id` | `INT FK → publishers` | SteamSpy `publisher` | `ON DELETE CASCADE` |
| `release_date` | `DATE` | ⚠️ **Steam Store API** | SteamSpy'da **yok** — şu an NULL kalacak |
| `price` | `INT` | SteamSpy `price` | Cent cinsinden (örn. `1999` = $19.99) |
| `initial_price` | `INT` | SteamSpy `initialprice` | İndirim öncesi fiyat |
| `discount` | `INT` | SteamSpy `discount` | Yüzde |

---

### 2.4 `review_stats`
Review sayıları ve türev metrikler. `games`'ten ayrı tutulmasının sebebi: bunlar **zamanla değişen** değerler, `games` ise statik künye bilgisi. İleride tarihli snapshot almak istersen bu tablo hazır.

| Kolon | Tip | Kaynak | Not |
|---|---|---|---|
| `appid` | `INT FK → games` | | |
| `positive` | `INT` | SteamSpy `positive` | **Target üretiminde kullanılıyor** |
| `negative` | `INT` | SteamSpy `negative` | **Target üretiminde kullanılıyor** |
| `owners_min` | `BIGINT` | SteamSpy `owners` (parse) | `"100,000 .. 200,000"` → alt sınır |
| `owners_max` | `BIGINT` | SteamSpy `owners` (parse) | üst sınır |
| `ccu` | `INT` | SteamSpy `ccu` | Anlık eşzamanlı oyuncu |
| `userscore` | `INT` | SteamSpy `userscore` | Çoğu satırda 0 |
| `average_forever` | `INT` | SteamSpy `average_forever` | Dakika |
| `median_forever` | `INT` | SteamSpy `median_forever` | Dakika |

---

### 2.5 `genres` + `game_genres`
Tür sözlüğü ve many-to-many bağlantı tablosu. Bir oyunun birden çok türü, bir türün binlerce oyunu var.

**`genres`**
| Kolon | Tip |
|---|---|
| `genre_id` | `INT GENERATED ALWAYS AS IDENTITY PK` |
| `genre_name` | `TEXT UNIQUE NOT NULL` |

**`game_genres`** — junction
| Kolon | Tip |
|---|---|
| `appid` | `INT FK → games` |
| `genre_id` | `INT FK → genres` |
| **PK** | `(appid, genre_id)` composite |

**Kaynak:** ⚠️ SteamSpy `appdetails` → `genre` **veya** Steam Store API → `genres[].description`. **`all` endpoint'inde yok.**

---

### 2.6 `tags` + `game_tags`
Kullanıcı etiketleri. Genres'ten farkı: tag'ler kullanıcı tarafından oylanıyor, ağırlık (vote count) taşıyor.

**`tags`**
| Kolon | Tip |
|---|---|
| `tag_id` | `INT GENERATED ALWAYS AS IDENTITY PK` |
| `tag_name` | `TEXT UNIQUE NOT NULL` |

**`game_tags`** — junction
| Kolon | Tip | Not |
|---|---|---|
| `appid` | `INT FK → games` | |
| `tag_id` | `INT FK → tags` | |
| `votes` | `INT` | Tag'in oy sayısı — ağırlık olarak kullanılabilir |
| **PK** | `(appid, tag_id)` composite | |

**Kaynak:** ⚠️ SteamSpy `appdetails` → `tags` (dict: `{"Indie": 1234, "Action": 890}`). **`all` endpoint'inde yok.**

---

## 3. İlişki Şeması

```
developers (1) ──┐
                 ├──< games (appid PK) >──(1) review_stats
publishers (1) ──┘        │
                          ├──< game_genres >── genres
                          │
                          └──< game_tags >── tags
```

- `developers → games`: one-to-many
- `publishers → games`: one-to-many
- `games → review_stats`: one-to-one
- `games ↔ genres`: many-to-many (`game_genres`)
- `games ↔ tags`: many-to-many (`game_tags`)

**Insert sırası (FK zinciri):**
```
1. developers, publishers   (bağımsız)
2. games                    (1'e bağımlı)
3. review_stats             (2'ye bağımlı)
4. genres, tags             (bağımsız)
5. game_genres, game_tags   (2 ve 4'e bağımlı)
```
Bu sırayı bozarsan FK violation alırsın.

---

## 4. Feature Kullanım Kararları (Leakage Analizi)

Kural: **Oyun çıkmadan önce bilinemeyen hiçbir şey feature olamaz.**

### ❌ KULLANILMAYACAK — Leakage

| Alan | Neden |
|---|---|
| `positive`, `negative` | **Target'ın kendisi.** Sadece etiket üretiminde kullanılır. |
| `owners_min`, `owners_max` | Çıkıştan sonra oluşur. Ayrıca başarıyla doğrudan korele — modele "cevabı" verir. |
| `ccu` | Çıkış sonrası anlık oyuncu sayısı. |
| `userscore` | Review skorunun türevi — target'ın kılık değiştirmiş hali. |
| `average_forever`, `median_forever` | Oynanma süresi, çıkış sonrası ölçülür. |
| `average_2weeks`, `median_2weeks` | Aynı sebep. |
| `discount`, `price` (güncel) | Çıkış sonrası kampanyaları yansıtıyor. `initial_price` kullan. |
| Metacritic skoru | Çıkışla eşzamanlı/sonrası, ayrıca review'la yüksek korelasyon. |

### ✅ KULLANILACAK — Çıkış öncesi bilinebilir

| Feature | Kaynak | Not |
|---|---|---|
| `initial_price` | `games.initial_price` | Fiyatlandırma stratejisi çıkıştan önce belli |
| `is_free` | `initial_price == 0` | Türev |
| `developer_id` → `dev_game_count` | Agregasyon | Geliştiricinin geçmiş oyun sayısı — deneyim proxy'si |
| `publisher_id` → `pub_game_count` | Agregasyon | Yayıncı ölçeği |
| `is_self_published` | `developer == publisher` | Indie sinyali |
| `release_month`, `release_year` | `games.release_date` | ⚠️ Store API gerekli |
| `genre` one-hot | `game_genres` | ⚠️ İkinci tur gerekli |
| `genre_count` | `game_genres` | Kaç türe girdiği |

### ⚠️ GRİ ALAN — `tags`

Tag'ler kullanıcılar tarafından **çıkıştan sonra** oylanıyor. Ama tag isimleri büyük ölçüde oyunun içeriğini tarif ediyor (`Roguelike`, `Pixel Graphics`) — bunlar çıkıştan önce de bilinen şeyler. Oy sayısı ise popülerlik taşıyor, o leakage.

**Karar:** İki model kur, karşılaştır.
- **Model A:** tag'siz (temiz, savunulabilir)
- **Model B:** tag isimleri var ama `votes` **yok** (binary presence)

Aradaki fark küçükse → A'yı kullan, README'de gerekçeyi yaz. Fark büyükse → leakage şüphesi, A'da kal.

`votes` kolonu **hiçbir modelde feature olmayacak.**

---

## 5. Filtreleme Kuralları

| Kural | Değer | Gerekçe |
|---|---|---|
| Minimum review | `positive + negative >= 50` | Az review'da oran çok gürültülü |
| Sonuç satır sayısı | **26.432 oyun** | 47k'dan filtrelendi |
| Target eşiği | `ratio >= 0.80` | Steam'in "Very Positive" etiketine denk geliyor |
| Sınıf dağılımı | **%53.06 pozitif** | Dengeli — SMOTE/oversampling **gerekmiyor** |

---

## 6. Yapılacaklar

- [ ] `data/raw/` altındaki 51 JSON'u parse et
- [ ] `developers` + `publishers` unique set çıkar, toplu insert (`ON CONFLICT DO NOTHING`)
- [ ] `games` insert (`ON CONFLICT (appid) DO NOTHING` — idempotent olsun)
- [ ] `review_stats` insert (`parse_owners` ile owners string'ini böl)
- [ ] Doğrulama: satır sayıları, FK bütünlüğü, NULL oranları
- [ ] **İkinci toplama turu:** 26.432 appid için Steam Store API → `release_date`
- [ ] **İkinci toplama turu:** 26.432 appid için SteamSpy `appdetails` → `genre`, `tags`
- [ ] `genres`, `tags`, `game_genres`, `game_tags` doldur