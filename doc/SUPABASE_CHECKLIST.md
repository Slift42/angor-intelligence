# Supabase : mise en ordre des comptes (5 décembre 2026)

Constat de la bêta : l'inscription de Michael a échoué trois fois de suite, pour trois raisons différentes :

| Date | Symptôme | Cause |
|---|---|---|
| 02/12 | « L'e-mail de confirmation n'a pas pu être envoyé » | identifiant ou clé SMTP Brevo refusés (`535 Authentication failed` dans les journaux Auth) |
| 03/12 | « Load failed » | requête sans réponse (réseau mobile, VPN ou bloqueur) |
| 05/12 | « Adresse e-mail non confirmée » alors que le lien a été cliqué | lien **expiré** (durée par défaut : 1 h) ou déjà utilisé : Supabase renvoie vers `compte.html#error_code=otp_expired…`, que la page ignorait |

Côté site (v0.36.1), la page « Mon compte » explique désormais chacun de ces cas et propose **« Renvoyer l'e-mail de
confirmation »**. Côté Supabase, la liste ci-dessous est à vérifier une fois, dans l'ordre (≈ 15 minutes).

## 1. Débloquer un compte tout de suite (SQL Editor)

Supabase → **SQL Editor** → **New query**, remplacer l'adresse, **Run** :

```sql
update auth.users
   set email_confirmed_at = now()
 where email = 'adresse@exemple.com'
   and email_confirmed_at is null;
```

Résultat attendu : `1 row affected` (0 = déjà confirmé ou adresse mal saisie). La personne se connecte ensuite et voit
« En attente de validation » ; l'administrateur la valide dans Angor (Administration → Utilisateurs).

## 2. Liste de contrôle

| # | Où (Supabase) | Réglage attendu | Pourquoi |
|---|---|---|---|
| 1 | Authentication → Emails → **SMTP Settings** | Custom SMTP activé ; Host `smtp-relay.brevo.com`, port `587` ; **Username = le « Login » de l'onglet SMTP de Brevo** (`…@smtp-brevo.com`) ; **Password = une clé SMTP** (pas une clé API) ; expéditeur `no-reply@angor.fr` | sans cela : `535 Authentication failed` |
| 2 | Authentication → **URL Configuration** | Site URL `https://angor.fr` ; Redirect URLs : `https://angor.fr/**` | sinon le lien de l'e-mail renvoie au mauvais endroit |
| 3 | Authentication → Sign In / Providers → **Email** | **Confirm email** activé ; **Email OTP Expiration** = `86400` (24 h, au lieu de 3600 par défaut) | un lien d'une heure expire avant d'être lu |
| 4 | Authentication → **Rate Limits** | e-mails : 30 par heure au moins | évite « Trop de tentatives » pendant la bêta |
| 5 | Authentication → Emails → **Templates** | modèles « Confirm signup » et « Reset password » traduits en français, signés Angor Intelligence | e-mails compréhensibles et moins souvent classés en indésirables |
| 6 | Brevo → Senders | ne garder que `no-reply@angor.fr` (DKIM et DMARC verts) ; supprimer l'expéditeur Gmail | Gmail refuse les envois « en son nom » par un tiers (bandeau « freemail ») |
| 7 | Authentication → **Users** | supprimer les comptes de test et les inscriptions restées à moitié | évite « Un compte existe déjà » |

## 3. Test de bout en bout (5 minutes, avec une adresse personnelle)

1. angor.fr/compte.html → **Créer un compte** → l'e-mail arrive de `no-reply@angor.fr` en moins d'une minute.
2. Cliquer le lien → la page affiche « En attente de validation ».
3. Se déconnecter, puis **Mot de passe oublié** → l'e-mail arrive, le lien ouvre « Nouveau mot de passe ».
4. En cas d'échec : Supabase → **Logs → Auth** (la ligne `/signup` ou `/recover` donne la vraie raison) et Brevo →
   **Transactionnel → Logs**.
