# שדרוג Bayit הקיים ב־Render וב־Supabase

הגרסה המאוחסנת משתמשת ב־Supabase Auth וב־PostgreSQL. כל חשבון מנהל נתונים משלו. לאחר ההגדרה ממשיכים להשתמש בכתובת `onrender.com` הקיימת.

## 1. הגדרת Supabase

1. פתחי פרויקט במסלול Free ב־[Supabase](https://supabase.com/dashboard). השתמשי באותו פרויקט לכל ההגדרות בהמשך.
2. בפרויקט לחצי **Connect → Session pooler**, והעתיקי את כתובת החיבור של מנהל המסד. זה חיבור ל־IPv4 בפורט `5432`. השלימי את הסיסמה של מסד הנתונים במקום `[YOUR-PASSWORD]`. אם הסיסמה כוללת תווים כמו `@`, `#` או `/`, צריך לקודד אותם כ־URL. [איך למצוא את כתובת החיבור](https://supabase.com/docs/guides/database/connecting-to-postgres)
3. בחרי **Database → Settings → SSL Configuration → Download Certificate** ושמרי את הקובץ בשם `supabase-ca.crt` בתיקייה מחוץ למאגר. אפשר להפעיל גם **Enforce SSL** כדי להצפין את החיבור של ה־pooler למסד. ההגדרה מאתחלת את המסד ומנתקת חיבורים קיימים. [הגדרת SSL ב־Supabase](https://supabase.com/docs/guides/platform/ssl-enforcement)
4. שמרי את **Project URL** ואת ה־**Publishable key** שמתחיל ב־`sb_publishable_` מתוך **Settings → API Keys** או מסך **Connect**. [מפתחות API ב־Supabase](https://supabase.com/docs/guides/getting-started/api-keys)

## 2. הרשמה ואיפוס באמצעות דוא״ל

1. תחת **Authentication → Sign In / Providers** הפעילי **Email**, **Allow new users to sign up** ו־**Confirm email**. הגדירי אורך סיסמה מינימלי של 8 תווים לפחות ואת תוקף הקוד לשעה לכל היותר. המסכים מקבלים קוד של 6 עד 10 ספרות. [הגדרות Auth](https://supabase.com/docs/guides/auth/general-configuration)
2. תחת **Authentication → URL Configuration** הגדירי **Site URL** לכתובת ה־HTTPS הקיימת של Bayit ב־Render. האימות באתר מתבצע באמצעות קוד שמעתיקים מהדוא״ל, כך שתבניות האימות של Bayit לא מצריכות כתובת Callback מיוחדת.
3. תחת **Authentication → Email Templates** עדכני את שתי התבניות הבאות. שמרי על `{{ .Token }}` בדיוק כפי שמופיע כאן. [משתני התבניות](https://supabase.com/docs/guides/auth/auth-email-templates)

**Confirm sign up**

```html
<p dir="rtl">קוד האימות לפתיחת חשבון ב־Bayit:</p>
<p><strong>{{ .Token }}</strong></p>
<p dir="rtl">יש להקליד את הקוד במסך אימות הדוא״ל באתר.</p>
```

**Reset password**

```html
<p dir="rtl">קוד איפוס הסיסמה שלך ב־Bayit:</p>
<p><strong>{{ .Token }}</strong></p>
<p dir="rtl">יש להקליד את הקוד במסך בחירת סיסמה חדשה באתר.</p>
```

4. כדי לשלוח קודים למשתמשים מחוץ לצוות הפרויקט, הפעילי **Authentication → Custom SMTP**. הזיני שם את כתובת השולח המאומתת, שרת SMTP, פורט, משתמש וסיסמה שקיבלת מספק הדוא״ל. התאימי את מגבלת שליחת הדוא״ל למכסה של הספק. Supabase שולחת את הדוא״ל ישירות, כך שפרטי SMTP נשארים ב־Supabase. בעלות על דומיין מאומת או עלות הספק תלויות בספק הדוא״ל שבחרת. שירות הדוא״ל המובנה מתאים לבדיקה עם חברי צוות הפרויקט בלבד ומוגבל לשתי הודעות בשעה. [הגדרת SMTP](https://supabase.com/docs/guides/auth/auth-smtp) · [מגבלות Auth](https://supabase.com/docs/guides/auth/rate-limits)

## 3. יצירת הטבלאות ומשתמש המסד של Bayit

בטרמינל PowerShell, עברי לתיקייה שבה נמצאים `run.py` ו־`requirements.txt`. התקיני תלויות והגדירי את הנתיב לתעודה שהורדת:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
$env:BAYIT_DB_CA_FILE = 'C:\path\to\supabase-ca.crt'
.\.venv\Scripts\python.exe -m bayit.manage migrate
.\.venv\Scripts\python.exe -m bayit.manage set-runtime-password
```

אם הסביבה `.venv` כבר קיימת, אפשר להתחיל בשורת `pip install`. אם `python` מפנה ל־Microsoft Store, השתמשי בנתיב של ה־Python המותקן במחשב ליצירת הסביבה.

כל פקודה מבקשת בהקלדה מוסתרת את כתובת החיבור **של מנהל המסד** משלב 1. בפקודה השנייה בחרי סיסמה אקראית נפרדת באורך 24 תווים לפחות ושמרי אותה במנהל הסיסמאות. זו הסיסמה של `bayit_runtime` בלבד. אפשר ליצור סיסמה שמורכבת מתווים בטוחים לשימוש בכתובת חיבור באמצעות `python -c "import secrets; print(secrets.token_urlsafe(32))"` במחשב שלך.

הפקודה `migrate` מתעדת את המיגרציות שהוחלו ומריצה רק קבצים חדשים. בהרצה חוזרת אפשר לצפות ל־`already up to date`. הסכימה `bayit` פרטית ו־RLS פעיל בכל טבלאות הדירה. המשתמש `bayit_runtime` מוגבל לטבלאות אלו. אין צורך להוסיף את `bayit` לרשימת **Exposed schemas** ב־Supabase. [RLS ב־Supabase](https://supabase.com/docs/guides/database/postgres/row-level-security)

## 4. הגדרת השירות הקיים ב־Render

פתחי את שירות Bayit **הקיים** ובחרי **Environment**. הוסיפי את המשתנים הבאים ובחרי **Save only** עד שהקוד המעודכן נמצא ב־GitHub. [משתני סביבה וקובצי סוד ב־Render](https://render.com/docs/configure-environment-variables)

| שם | ערך |
| --- | --- |
| `SUPABASE_URL` | כתובת הפרויקט, למשל `https://PROJECT-REF.supabase.co`. |
| `SUPABASE_PUBLISHABLE_KEY` | המפתח שמתחיל ב־`sb_publishable_`. |
| `BAYIT_DATABASE_URL` | כתובת ה־Session pooler של אותו פרויקט. החליפי את שם המשתמש `postgres.PROJECT-REF` ב־`bayit_runtime.PROJECT-REF` והשתמשי בסיסמה החדשה שיצרת ל־`bayit_runtime`. |
| `SECRET_KEY` | השאירי את הערך האקראי הקיים אם אורכו לפחות 32 תווים. אם חסר, צרי ערך אקראי חדש באמצעות הפקודה למעלה. |

תבנית לשדה `BAYIT_DATABASE_URL`:

```text
postgresql://bayit_runtime.PROJECT-REF:RUNTIME-PASSWORD@POOLER-HOST:5432/postgres
```

החליפי את `PROJECT-REF` ו־`POOLER-HOST` בפרטים המדויקים ממסך **Connect**, כולל הסיומת אחרי שם המשתמש. הסיסמה כאן היא זו של `bayit_runtime`. האפליקציה מחייבת אימות תעודה ושם שרת מול ה־CA של Supabase. [כתובת החיבור למשתמש מוגבל](https://supabase.com/docs/guides/database/connecting-to-postgres)

באותו דף, תחת **Secret Files**, הוסיפי `supabase-ca.crt` והדביקי בתוכן את קובץ התעודה, כולל שורות `BEGIN CERTIFICATE` ו־`END CERTIFICATE`. Render יעמיד אותו בנתיב `/etc/secrets/supabase-ca.crt`. אם העלית בשם אחר, הוסיפי `BAYIT_DB_CA_FILE` עם הנתיב המלא. פרטי החיבור של מנהל המסד נשארים אצלך ואינם שדות של Render. [Secret Files ב־Render](https://render.com/docs/configure-environment-variables#secret-files)

## 5. העלאת הגרסה ל־GitHub ול־Render

1. העלי את תוכן תיקיית `bayit` המעודכנת למאגר שכבר מחובר ל־Render, באותו מיקום במאגר. `hosted.py`,‏ `requirements.txt`,‏ `render.yaml`,‏ `migrations/` ותיקיית חבילת `bayit/` צריכים להופיע לצד `run.py`. השאירי את `.venv`, תיקיית `instance`, הגיבויים, התעודה וקובצי `.env` מחוץ ל־GitHub.
2. אם השירות מנוהל ב־**Blueprint**, השאירי את ה־Blueprint הקיים, ודאי שסונכרן עם `render.yaml` החדש, ובדקי שהמשתנים שהוספת מופיעים בשירות. ב־Blueprint קיים שדות `sync: false` חדשים ממולאים ידנית ב־Environment. [הגדרת Blueprint](https://render.com/docs/infrastructure-as-code) · [משתנים ידניים ב־Blueprint](https://render.com/docs/blueprint-spec#prompting-for-secret-values)
3. אם השירות הוגדר ידנית כ־**Web Service**, ודאי שההגדרות בשירות הקיים הן הערכים הבאים. שדה **Root Directory** מצביע לתיקייה במאגר שמכילה את `run.py`. אם הוא בשורש המאגר, השאירי את השדה ריק.

| שדה | ערך |
| --- | --- |
| Build Command | `pip install -r requirements.txt` |
| Start Command | `waitress-serve --listen=0.0.0.0:$PORT hosted:app` |
| Health Check Path | `/healthz` |
| Instance Type | `Free` |

4. הפעילי **Manual Deploy → Deploy latest commit** אם הפריסה לא התחילה אוטומטית. המתיני ל־**Live** ופתחי את כתובת האתר הקיימת. מסך הכניסה צריך להופיע. אם הפריסה נכשלה, בדקי **Logs**. `Run the Bayit database migrations` מצביע על שלב 3, ו־`Could not verify` מצביע בדרך כלל על חיבור ה־pooler, הסיסמה של המשתמש המוגבל או התעודה.

מסלול Free של Render עשוי להתעורר לאט אחרי חוסר פעילות. המידע בגרסה הזו נשמר ב־Supabase, ולכן פריסה או אתחול של Render אינם מאפסים אותו. גם פרויקט Supabase חינמי עשוי להיעצר אחרי כשבוע ללא פעילות, ואפשר להפעיל אותו שוב דרך החשבון. [Render Free](https://render.com/docs/free) · [Supabase Free](https://supabase.com/pricing)

## 6. העברת נתונים קיימים, רק אם יש לך גיבוי SQLite

העתיקי את `instance/bayit.sqlite3` הישן לאחר סגירת השרת המקומי. שמרי את הגיבוי מחוץ למאגר. אם המסד היה רק על Render Free ונמחק בעקבות אתחול, צריך עותק שנשמר קודם כדי להעביר אותו. `demo.sqlite3` ו־`portfolio.sqlite3` בדרך כלל מכילים נתוני הדגמה.

1. הירשמי ל־Bayit החדש, אמתּי את כתובת הדוא״ל והשאירי את החשבון ריק עד אחרי הייבוא. החליפי בדוגמאות את הנתיב ואת `your@email.example` בפרטים שלך.
2. הריצי **תצוגה מקדימה** במחשב שלך עם אותה תעודה וכתובת מנהל מסד:

```powershell
.\.venv\Scripts\python.exe -m bayit.manage import-legacy 'C:\backups\bayit.sqlite3' --owner-email 'your@email.example'
```

3. בדקי שהדוא״ל, `owner_id` ומספר הרשומות נכונים. לביצוע ההעברה הוסיפי את המזהה שהופיע בתצוגה המקדימה:

```powershell
.\.venv\Scripts\python.exe -m bayit.manage import-legacy 'C:\backups\bayit.sqlite3' --owner-email 'your@email.example' --owner-id 'USER-UUID-FROM-PREVIEW' --apply
```

הייבוא קורא את הגיבוי ללא שינוי, מוודא שלמות ומעביר את כל הרשומות בעסקה אחת. הוא שומר את הסכומים, ימי המגורים, החלוקות ותאריכי התשלום כפי שנשמרו. הוא עוצר אם החשבון כבר מכיל נתונים או אם אותו גיבוי שויך לחשבון אחר. הרצה חוזרת עבור אותו חשבון מחזירה `already_imported`. אם החלטת במפורש להעביר קובץ שמסומן כנתוני הדגמה, הוסיפי `--include-demo` לשתי הפקודות.

## 7. בדיקות אחרי שהאתר עולה

1. הירשמי עם שתי כתובות דוא״ל בחלונות נפרדים ואשרי את הקודים שהגיעו. צרי בחשבון אחד שותף וחשבון וסמני תשלום. ודאי שהחשבון השני נשאר ריק.
2. התנתקי והתחברי מחדש. ודאי שהסכומים והתשלום נשמרו. בדקי גם איפוס סיסמה עם קוד שנשלח לדוא״ל.
3. בצעי **Restart service** ב־Render ובדקי שוב את החשבון. לאחר הפריסה הבאה חזרי על אותה בדיקה. עבור שינוי עתידי בסכימה הריצי את `migrate` לפני פריסת גרסה שמשתמשת בטבלאות החדשות.

הבדיקות המקומיות מכסות הרשאות API ו־RLS, מעבר בין מיגרציות ואתחול דרך מסד PostgreSQL לבדיקות. משלוח דוא״ל, התעודה והחיבור האמיתי ל־Supabase נבדקים אחרי ההגדרה בחשבונות שלך.
