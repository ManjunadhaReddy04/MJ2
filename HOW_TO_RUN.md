# How to Run and Terminate the System

This guide outlines how to set up the system on a brand new computer, how to run it, and how to safely shut it down.

---

## 🛠️ 1. First-Time Setup (On a New System)

If you are moving this project to a new computer, you must run these setup steps **once** before the system will work. 

**Prerequisites:**
You need to install [Python (3.10+)](https://www.python.org/downloads/) and [Node.js (LTS version)](https://nodejs.org/) on the new computer first!

### Step 1: Install Backend Dependencies
1. Open a terminal and navigate to the backend folder:
   ```powershell
   cd "d:\traffic incident\backend"
   ```
2. Install all required Python packages (including YOLO, computer vision, and API libraries):
   ```powershell
   pip install -r requirements.txt
   ```

### Step 2: Install Frontend Dependencies
1. Open a terminal and navigate to the frontend folder:
   ```powershell
   cd "d:\traffic incident\frontend"
   ```
2. Install all required React and web packages:
   ```powershell
   npm install
   ```

*(Once the above is done, you never have to do it again on that computer.)*

---

## 🚀 2. Starting the System

You need to run the backend and frontend in **two separate terminal windows**.

### Step 1: Start the Backend (AI & API)
The backend handles the YOLOv8 AI object detection, database connections, and API endpoints.

1. Open **Terminal 1**
2. Change into the backend directory:
   ```powershell
   cd "d:\traffic incident\backend"
   ```
3. Run the Python server:
   ```powershell
   python main.py
   ```
*(You should see an output indicating the models have loaded and the server is running on `http://localhost:8000`)*

### Step 2: Start the Frontend (React Dashboard)
The frontend is the web user interface you interact with in your browser.

1. Open **Terminal 2**
2. Change into the frontend directory:
   ```powershell
   cd "d:\traffic incident\frontend"
   ```
3. Start the development server:
   ```powershell
   npm run dev
   ```
4. Once it says `Network: use --host to expose`, **Ctrl + Click** the `http://localhost:5173/` link, or open your web browser and go to `http://localhost:5173/`. 

---

## 🛑 3. How to Terminate the System

When you are done testing and want to shut down the system, you need to stop both servers.

1. Go to **Terminal 1** (Backend), hold down **Ctrl** and press **C**. It will safely shut down the Python server.
2. Go to **Terminal 2** (Frontend), hold down **Ctrl** and press **C**. It might ask `Terminate batch job (Y/N)?` — type **Y** and press Enter.

Both systems are now completely shut down.

---

## 💡 Quick Tips & Test Commands

**1. Testing with Synthetic Data**
If you want to fill your dashboard with realistic testing data (without waiting for real video analysis), open a terminal and run your database seeder script:
```powershell
cd "d:\traffic incident\backend"
python seed_db.py 100
```
*(This commands adds 100 incidents to your database instantly. Refresh the browser Dashboard to see them!)*

**2. Where to drop Videos**
To analyze your custom traffic videos, place them in the following folder:
`d:\traffic incident\backend\data\sample_videos\`

Once there, you can upload them easily through the **Live Monitor** page on the frontend Dashboard.
