# LionLift

A number of Penn State Abington students lack consistent access to a car and/or easy access to public transportation. In some instances, students have resorted to regular Uber use, which can be cost-prohibitive. We are seeking a ride-share app, that would be limited to the PSU Abington Community. The app would allow drivers and riders to identify one another based on location and timing. Drivers could include conditions (i.e. time parameters, expected payment mode and amount, cost differential for set meeting place and/or for door to door) and riders could post the same in terms of need. Payment mechanism would not be included within the app, but parties can choose acceptable payment methods (Venmo, Zelle, cash, gas, etc.).

## Getting Started

**1. Install prerequisites**
  - Node.js
  - Expo Go (Mobile app that enables testing on device)

> [!TIP]
> Confirm Node.js is installed using `node --version`.

**2. Clone the repository**
```sh
git clone https://github.com/WillMirabella/LionLift.git
```
> [!TIP]
> Confirm successful clone using `git status`, which should return `On branch main`.

**3. Checkout a branch task**
```sh
git checkout -b name/task#/description-of-task
```
> [!NOTE]  
> An example of the template in use is _will/task21/design-user-card_.

**4. Run app**

```sh
cd frontend
npm install
npx expo start
```

## Backend Setup

**1. Install prerequisites**
- Python 3.10 or newer
- PostgreSQL

**2. Navigate to the backend directory**

```sh
cd backend
```

**3. Create and activate a virtual environment**

Windows:
```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
```

macOS/Linux:
```sh
python3 -m venv .venv
source .venv/bin/activate
```

**4. Install dependencies**

```sh
pip install -r requirements-dev.txt
pip install geopy==2.5.0
```

**5. Configure environment variables**

Copy the example environment file:

Windows:
```powershell
Copy-Item .env.example .env
```

macOS/Linux:
```sh
cp .env.example .env
```

Update `.env` with your Gmail address and Gmail app password if you want email verification codes sent through Gmail. Otherwise, verification codes will be printed in the Flask terminal.

**6. Configure PostgreSQL**

Make sure PostgreSQL is running and configure the database connection in `db.py` to match your local PostgreSQL credentials.

**7. Start the backend**

```sh
python app.py
```

The Flask backend runs at `http://localhost:8000`.

**8. Run backend tests**

```sh
python -m pytest tests -v
```


## Documents

### UML Diagram
<img width="1008" height="700" alt="image" src="https://github.com/user-attachments/assets/fd9bd10e-b21d-4f5f-bc76-d5c19e5dcf42" />
