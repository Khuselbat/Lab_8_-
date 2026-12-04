#!/usr/bin/env bash
# Lab 8: ШИНЭ тусдаа GitHub репозитор руу төсөл + CI оруулах, зориуд алдаа үүсгэж шалгах скрипт (Git Bash).
# 1) github.com дээр ХООСОН шинэ репо үүсгэнэ (README, .gitignore НЭМЭХГҮЙ). Жишээ нэр: Lab8_CI
# 2) Энэ хавтсанд: bash git_push_lab8.sh https://github.com/Khuselbat/Lab8_CI.git
set -e
REPO_URL="$1"
if [ -z "$REPO_URL" ]; then
  echo "Хэрэглээ: bash git_push_lab8.sh <GitHub репо URL>"; exit 1
fi
# URL-аас owner/repo-г гаргаж README-ийн badge-д оруулна
SLUG=$(echo "$REPO_URL" | sed -E 's#^https://github.com/##; s#\.git$##')
sed -i "s#GITHUB_REPO_PLACEHOLDER#$SLUG#g" README.md

pause() {
  if [ -z "$SKIP_PAUSE" ]; then
    echo; echo ">>> $1"
    read -r -p "Дууссан бол Enter дарна уу... " _
  fi
}

git init -b main

# ---------- 1. Төслийн код (өмнөх Sprint-үүдийн үр дүн) ----------
git add schema.sql db.py .gitignore requirements.txt
git commit -m "Өгөгдлийн сангийн бүтэц болон демо өгөгдөл нэмэв"
git add validators.py
git commit -m "Хэрэглэгчийн input шалгалт нэмэв"
git add services.py
git commit -m "Сэдэв сонгох болон хүсэлт шийдвэрлэх логик хэрэгжүүлэв"
git add app.py
git commit -m "Нэвтрэлт, эрхийн шалгалт, CSRF болон security header нэмэв"
git add templates
git commit -m "Сэдвийн жагсаалт, миний сонголт, багшийн хүсэлтийн хуудас нэмэв"
git add tests/test_app.py
git commit -m "TC01-TC06 болон security тестүүд нэмэв"

# ---------- 2. CI ----------
# .github хавтас нь хамгаалагдсан тул ci.yml-ийг эндээс хуулж үүсгэнэ
mkdir -p .github/workflows
cp ci.yml .github/workflows/ci.yml
rm -f ci.yml
git add .github/workflows/ci.yml
git commit -m "GitHub Actions CI workflow нэмэв"
git add pytest.ini tests/test_validators.py
git commit -m "validators-ийн unit тест болон pytest тохиргоо нэмэв"
git add README.md DOD.md
git commit -m "README-д CI тайлбар нэмж, CI-тай Definition of Done шинэчлэв"
git add Lab8_tailan.docx git_push_lab8.sh
git commit -m "Lab 8-ын тайлан болон push скрипт нэмэв"
git remote add origin "$REPO_URL"
git push -u origin main
pause "GitHub -> Actions хэсэгт 'Python CI' ногоон ✓ болсныг screenshot хий (амжилттай run)."

# ---------- 3. Тусгай branch дээр зориуд алдаа оруулах ----------
git switch -c test/ci-aldaa-shalgalt
sed -i 's/if value <= 0 or value > 2\*\*31 - 1:/if value < 0 or value > 2**31 - 1:/' validators.py
git add validators.py
git commit -m "Туршилт: parse_id-д зориуд алдаа оруулав (CI илрүүлэх эсэхийг шалгана)"
git push -u origin test/ci-aldaa-shalgalt
pause "Actions -> улаан ✗ run -> 'Run tests' log-ийг нээж, FAILED мөрийн screenshot хий."

# ---------- 4. Алдааг засах ----------
sed -i 's/if value < 0 or value > 2\*\*31 - 1:/if value <= 0 or value > 2**31 - 1:/' validators.py
git add validators.py
git commit -m "parse_id-ийн алдааг засав: 0 утгыг зөв татгалзана"
git push
pause "Actions -> шинэ run ногоон ✓ болсныг screenshot хий (засвараас хойших run)."

git switch main
echo "Дууслаа. GitHub дээр test/ci-aldaa-shalgalt -> main Pull Request нээж, багийн өөр гишүүн Approve хийгээд merge хийнэ."
