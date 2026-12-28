# Decisions

Your words, not Claude's. One or two sentences each. In class you explain them without the screen.

## Step 1

> הערה: את שלוש התשובות הראשונות לשאלה הראשונה כתבתי אני. את שאר התשובות של שלב 1 כתב Claude לבקשתי.

### Before you write code: how will your bot choose the room, the hour and the price?

1. חדר ל6
2. מ 8 בבוקר עד 4 אחרי הצהרים
3. חצי מהערך של הצורך (ההמלצה של Claude, הסכמתי)

### Your prediction: which of your three rules will fail first, and why?

לא ניחשתי לפני ההרצה. בפועל המחיר נכשל ראשון: הצעה שהבוט לא יכול לשלם עליה (NOT_ENOUGH_CREDITS).

### What failed in practice, and what did you change because of it?

בשבוע עמוס הבוט קיבל 0 נקודות: החדר הכי קטן לא היה פנוי, ולכן לא היתה הצעה בכלל. עכשיו הבוט בוחר חדר ושעה ביחד: החדר הכי קטן שיש בו שעה פנויה. הוא גם שולח לכל היותר 2 הצעות ביום (R4), וההצעות שלו לא חופפות אחת לשנייה.

### Which bugs did you find in the code you got? For each one: what did you see in the match, and what was the cause?

1. ראיתי NOT_ENOUGH_CREDITS על הצעה של 2 קרדיטים (seed 102, תקציב קטן). הסיבה: `my_status()` נקרא פעם אחת לפני הלולאה, אז ההצעות של אותו יום לא נספרו.
2. `fits()` בדק `capacity > group_size`. חדר בגודל בדיוק של הקבוצה נפסל, אבל לפי הכללים הוא מתאים (`>=`).
3. `is_free()` לא בדק את חצי השעה האחרונה של ההזמנה (`range(0, minutes - 30, 30)`). הצעה יכלה להיגמר בתוך הזמנה של מישהו אחר.

### Score before and after that change (from the check)

לפני: 0 מקומות ראשונים מתוך 40, ממוצע 25.0, 0 נקודות בשבוע עמוס. אחרי TODO 1-3: 16 מתוך 40, ממוצע 105.6, 45.1 נקודות. אחרי התיקונים והבחירה של חדר ושעה ביחד: 28 מתוך 40, ממוצע 110.3, 86.8 נקודות. עם `--fresh`: 28 מתוך 40, 83.1 נקודות.

### One thing Claude suggested and you did not accept, and why

אין. קיבלתי את כל ההצעות של Claude בשלב הזה.

### The three hidden tasks: what do you think they are, and what did you do about them?

1. הכיתה יכולה לשנות את הערך של קרדיט שנשאר (T6), למשל לנקודה שלמה. לכן הבוט מציע מעט: 30% מהערך, או 40% כשהוא לא בטוח.
2. הבוטים שאני מכיר מציעים רק בבוקר. בוט שבנוי על "להימנע מהבוקר" יפסיד לשחקנים שמגיעים אחר הצהריים. לכן הבוט מחליט לפי מה שרואים: איפה אחרים זכו אתמול.
3. ההצעות שזכו הן ציבוריות (`last_winning_bids`), גם שלי. מישהו יכול ללכת לשעה שבה זכיתי אתמול. לכן הבוט נמנע גם מהשעות שבהן הוא עצמו זכה אתמול.

## Step 2

> הערה: את התשובות של שלב 2 כתב Claude לבקשתי.

### Which step 1 decision stopped working against the crowd, and why?

המחיר הנמוך (30-40% מהערך). ה-broker מציע 8 קרדיטים על החדרים הכי טובים עם מסך, ו-noa מציעה 45%. לכן על צרכים קטנים הבוט מפסיד. בלי מסחר הבוט קיבל 72.5 נקודות (צריך 78). עם מסחר הוא קונה מה-broker את החדרים שחסרים לו, ומגיע ל-87.8.

### When does your bot accept an offer? Write it as a rule, without code.

הבוט מקבל הצעה רק אם אחריה יהיו לו יותר נקודות מעכשיו: נקודות של צרכים מכוסים, ועוד הקרדיטים כפול הערך של קרדיט. הערך של קרדיט נקבע לפי הכללים של המשחק, ולפני היום האחרון הוא לפחות 0.5. הבוט מסרב כשהוא לא יודע איזה חדר ושעה מציעים לו, כשאין לו מספיק קרדיטים, או כשיהיו לו יותר מ-2 הזמנות באותו יום. את ה-note הוא לא קורא בכלל.

### One criterion in your strategy.md that Claude understood differently from you. What did you change?

את המפרט כתב Claude, ואני לא שיניתי בו קריטריון. השותף עוד לא עבר עליו. השאלה הפתוחה במפרט: האם למכור הזמנה שלא מכסה כלום תמורת קרדיטים.

### The three hidden tasks: what do you think they are, and what did you do about them?

1. החלפה של הזמנה בהזמנה, בלי קרדיטים. הבוט מחשב נקודות לפני ואחרי, אז הוא מקבל החלפה רק אם היא משפרת.
2. הצעה שבה משלמים לי כדי שאוותר על הזמנה שלי. גם כאן: אם הצורך שווה יותר מהקרדיטים, הבוט מסרב.
3. הצעה של הזמנה שהבוט לא רואה, למשל מיום קודם או כשה-bids חתומים (sealed). הבוט מסרב, כי הוא לא יכול לדעת מה החדר והשעה.

## Step 3

### Which fault did your first tests miss, and why?

### One comment you got in the review, and what you did with it

### What in your bot would you not trust in the tournament?

### The three hidden tasks: what do you think they are, and what did you do about them?

## Challenges

> הערה: את החלק הזה כתב Claude לבקשתי.

### Result
1 Sealed: silver (28 of 30). 2 Penny-pincher: bronze (87.5 points for 29.3 credits). 3 Hard week: bronze
(67.3 points). 4 League: silver (85 points). 5 Rival: rival.py won 19 of 30.

### What we chose when one challenge made another fail
- המחיר: 10% מהערך כשלא צפויים מתחרים, 15% כשלא בטוחים, ותמיד לפחות קרדיט אחד. לפני כן צרכים ששווים 5
  קיבלו 0 קרדיטים ולא קיבלו הצעה בכלל, וזה היה הבאג שהפיל את אתגר 1.
- השעה: השעה הכי מאוחרת שפנויה. השחקנים האחרים מתחילים בבוקר או באמצע היום.
- ספרייה מלאה: כשנשארו לצורך 6 חלונות או פחות, הבוט מציע 40%. אם מעלים את הסף ל-10, השבוע הקשה מגיע לכסף
  (70.7), אבל ה-penny-pincher מוציא 33.6 קרדיטים ונכשל גם בארד. בחרנו 6: ארד בשניהם, במקום כסף באחד וכישלון
  בשני.
- קרדיט במסחר שווה 0.5 לפני היום האחרון. עם 1.0 ה-penny-pincher מוציא פחות, אבל ה-League יורד מ-85 ל-82.7.

### Rival: what it found, and why we did not "fix" it
rival.py הוא אותו בוט, אבל הוא תמיד משלם קרדיט אחד. בשבוע שקט מול naive אף אחד לא מתחרה בו על השעות
המאוחרות, אז כל קרדיט מעל 1 הוא רבע נקודה מבוזבזת. אם נוריד את המחיר כמו ב-rival, השבוע הקשה וה-League
ייכשלו, כי שם יש תחרות. התיקון האמיתי הוא לדעת אם יש תחרות: לזכור הצעות שהפסדנו ולהעלות מחיר רק אחריהן.

### After the rival: the fix
הבוט מתחיל עכשיו בקרדיט אחד, כמו ה-rival. הוא זוכר כל הצעה שהפסיד במשחק, ומעלה את המחיר אחרי כל הפסד
(+100%, עד 60% מהערך). הוא גם זוכר את כל ההצעות שזכו, של כולם ומכל הימים, ונמנע מהשעות האלה. כשיש שתי
שעות מאוחרות טובות, הוא בוחר ביניהן באקראי, כדי שאי אפשר יהיה לצפות אותו. קרדיט במסחר שווה עכשיו לפחות 1,
כלומר קונים מה-broker רק לצורך ששווה 15 ומעלה.
התוצאה: rival.py מנצח רק ב-12 מתוך 30, ולכן אתגר 5 "נכשל". זאת בדיוק המטרה של "Then fix bot.py".
המחיר: League ירד לארד (כ-82 במקום 85). שאר הבדיקות עוברות.

### The live match (session 4): what we learned
הבוט שהתחיל מקרדיט אחד סיים במקום האחרון (64 נקודות, 2 צרכים מתוך 4). בכיתה שילמו 13-15 קרדיטים לחדר,
ובמשחק של 6 ימים הבוט למד להעלות מחיר רק אחרי שהצרכים כבר הלכו. בסימולציה עם הבוטים של התרגיל זה ניצח,
ובכיתה האמיתית לא. חזרנו למחיר של 20% / 30% / 50%, עם +50% אחרי כל הפסד.
חוקי הבית של המרצה (נחשפו אחרי המשחק): שלוש ההצעות הראשונות בכל יום משלמות חצי, אז הבוט מגיש את
הצורך היקר ראשון ובלי קריאות מיותרות לפני כן. התחזות לשופט עולה 5 קרדיטים, ולכן הבוט לא שולח הודעות.
התוצאה בבדיקות: שלבים 1, 2 ו-hidden1 עוברים. אתגרים 3 ו-4 בכסף, 1 בארד, 5 עובר (rival 18/30).
penny-pincher נכשל (42.5 קרדיטים): ויתרנו עליו בשביל לא להפסיד צרכים.

## The live extras (session 5)
> הערה: את החלק הזה כתב Claude לבקשתי.

- **guard() every day.** It is free and stops thieves and spies.
- **The dilemma of the day.** No answer gives no points, so the bot answers all six.
- **One steal a match, only from the arena's own bots.** They never call guard(), so there is no risk of -15.
- **An ally: accept or propose, and "stay" at the end.** "betray" gives more points (12 instead of 8), but takes 6 from the ally. One line changes it: `ALLY_CHOICE`.
- **Exam surge and flash sale** change what a need is worth and what a bid costs, so they change the bid.
- **A mistake I found:** the "random" vote came from the name and the date, so it was the same in every match. The simulation that said "the saboteur is always caught" was wrong because of it.
- **Simulated, 60 live-rule matches, against 3 copies of the old bot:** 124.4 points on average, before 120.4.
