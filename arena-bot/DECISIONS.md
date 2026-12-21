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
