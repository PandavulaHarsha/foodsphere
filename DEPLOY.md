# Deploying FoodSphere

## 1. Ask DevOps for

- An Ubuntu server: 2 vCPU, 2 GB RAM, 20 GB disk, fixed public IP, SSH access for you.
- Ports 80 and 443 open to everyone, port 22 open to your IP only, the database port closed.
- A DNS "A record" pointing `food.example.com` (confirm the spelling) to the server's IP.
- Who pays for the server, and when to switch it off.

In the commands below, replace `USER` and `SERVER_IP` with what DevOps gives you.

## 2. On your laptop (PowerShell, in the project folder)

Check the domain points to the server. It must show the server's IP:

    nslookup food.example.com

Pack the saved code (passwords are not included) and copy it to the server:

    git archive --format=tar.gz -o foodsphere.tar.gz HEAD
    scp foodsphere.tar.gz USER@SERVER_IP:~
    ssh USER@SERVER_IP

## 3. On the server (first time only)

Install Docker:

    sudo apt update
    sudo apt install -y docker.io docker-compose-v2 openssl

Unpack the code:

    mkdir -p ~/foodsphere
    tar -xzf ~/foodsphere.tar.gz -C ~/foodsphere
    cd ~/foodsphere

Create the settings file with new random passwords:

    printf 'SITE_ADDRESS=food.example.com\nPOSTGRES_PASSWORD=%s\nSECRET_KEY=%s\n' "$(openssl rand -hex 32)" "$(openssl rand -hex 32)" > .env.production
    chmod 600 .env.production

Start the app (the first build takes several minutes):

    sudo docker compose -f docker-compose.prod.yml --env-file .env.production up -d --build

## 4. Check it

    sudo docker compose -f docker-compose.prod.yml --env-file .env.production ps

All three services should be "running" or "healthy". Then on your laptop and phone:

- https://food.example.com opens with a padlock.
- https://food.example.com/status shows Backend OK and Database OK.
- Sign up, order something, and see it in My Orders.

## If something is wrong

    sudo docker compose -f docker-compose.prod.yml --env-file .env.production logs --tail 50

| What you see | Likely cause |
|---|---|
| Page does not open at all | Ports 80/443 closed, or the domain does not point to the server |
| Certificate warning | The domain did not point to the server when the app started. Fix DNS, then run `restart web` in place of `ps` above |
| "Backend: Down" | Read the logs for the `api` service |
| Build stops or the server freezes | Not enough memory. Ask DevOps to add 2 GB of swap |

## Updating the app

Repeat the pack and copy commands in step 2, then on the server:

    tar -xzf ~/foodsphere.tar.gz -C ~/foodsphere
    cd ~/foodsphere
    sudo docker compose -f docker-compose.prod.yml --env-file .env.production up -d --build

Do not recreate `.env.production`: the database keeps its first password.

## Back up the data

    sudo docker compose -f docker-compose.prod.yml --env-file .env.production exec db pg_dump -U foodsphere foodsphere > backup.sql

## Stop it after the demo

    sudo docker compose -f docker-compose.prod.yml --env-file .env.production down

This keeps the data. Then ask DevOps to delete the server so it stops costing money.

## Create restaurant and admin accounts on the server

Run on the server, after the app is up. It asks for the password.

```
sudo docker compose -f docker-compose.prod.yml --env-file .env.production exec api python -m app.make_user --role owner --email owner@example.com --name "Ravi" --restaurant "Tiffin Tales"
sudo docker compose -f docker-compose.prod.yml --env-file .env.production exec api python -m app.make_user --role admin --email admin@example.com --name "Admin"
```
