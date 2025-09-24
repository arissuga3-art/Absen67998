# 📱 APLIKASI ABSENSI KARYAWAN - FULL STACK SERVERLESS

## 🎯 SOLUSI LENGKAP DALAM 1 DEPLOY

**✅ Frontend + Backend + Database** - Semua jalan di Netlify!  
**✅ Tidak perlu hosting terpisah**  
**✅ Deploy sekali, langsung siap pakai**  

---

## 🚀 CARA DEPLOY (5 MENIT)

### 1. DRAG & DROP
- Buka [netlify.com](https://netlify.com)  
- Drag folder ini ke dashboard Netlify
- Tunggu build (2-3 menit)

### 2. SETUP MONGODB (GRATIS)
- Buka [mongodb.com/atlas](https://mongodb.com/atlas)
- Buat cluster gratis
- Copy connection string

### 3. SET ENV VARIABLES
Di Netlify → Site Settings → Environment Variables:
```
MONGO_URL = mongodb+srv://user:pass@cluster.mongodb.net/
DB_NAME = absensi_karyawan
SECRET_KEY = secretkey123
```

**🎉 DONE! Aplikasi langsung jalan full-stack**

---

## 💎 FITUR LENGKAP

### 👤 User Management
- Register/Login dengan username & password
- Session persistent (30 hari tidak logout)
- JWT authentication

### ⏰ Absensi
- Check-in/Check-out dengan 1 klik
- Timer real-time jam/menit/detik
- Maksimal 3 sesi per hari
- Auto-calculate working hours

### 📊 Reporting  
- Rekap harian/bulanan/custom range
- Detail per sesi dan total hours
- Export data dalam format yang mudah dibaca

### 🔄 Data Management
- Reset data dengan backup otomatis
- Riwayat semua reset tersimpan
- Cloud storage aman di MongoDB

### 📱 UI/UX
- Responsive (mobile/tablet/desktop)
- Modern design dengan Shadcn UI
- Bahasa Indonesia lengkap
- Dark/Light theme support

---

## ⚡ TEKNOLOGI

- **Frontend**: React 19 + Shadcn UI + Tailwind
- **Backend**: Python Serverless Functions  
- **Database**: MongoDB Atlas (Cloud)
- **Hosting**: Netlify (Full-stack)
- **Authentication**: JWT dengan bcrypt

---

## 💰 BIAYA

**100% GRATIS** untuk usage normal:
- Netlify: 100GB bandwidth + 300 build minutes
- Netlify Functions: 125,000 requests/month
- MongoDB Atlas: 512MB storage

**Cukup untuk 500+ karyawan aktif!**

---

## 🆘 SUPPORT

Jika ada masalah deployment:
1. Cek environment variables sudah benar
2. Pastikan MongoDB Atlas allow semua IP
3. Tunggu cold start pertama (30 detik)

**Aplikasi production-ready tanpa setup server!** 🚀