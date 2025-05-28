import threading, subprocess, asyncio, sys, time, json

serverprocess = subprocess.Popen(r"'/home/aoi/Documents/Server 1.21.5/Run.sh'", stdout=subprocess.PIPE, stdin=subprocess.PIPE, shell=True)

for items in serverprocess.stdout:
    items = str(items)
    items = items[2:-5]
    if items[33:].startswith("Done ("):
        break
    else:
        pass

print("Server Init passed")

sys.path.append(r"/home/aoi/Documents/lib")

import discord
from aiohttp.client_exceptions import ClientConnectorError

class server_communication:
    def __init__(self):
        self.webhook = discord.Webhook.partial(1018730456860065853,'ff9cqgo8AHb1HRBr7eoBlGFXuw-djbw3Hdp7QaFY6HHlCd-Oe-I4f4R48Lyda1Zs86MY', adapter=discord.RequestsWebhookAdapter())
        self.messages = []
        # self.login = {}
        self.poscache = {}
        self.messagethread = threading.Thread(target=self.message_thread, daemon=True)
        self.messagethread.start()
        threading.Thread(target=self.queue_thread, daemon=True).start()

    async def server_send(self, text, player_name = None):
        try:
            if not player_name:
                await self.webhook.send(text, username="Minccraft Message Bot", avatar_url=r"https://cdn.discordapp.com/avatars/1141068500278976732/e0ee5705ed984d71862bc078ffef415c.webp?size=80")
            else:
                await self.webhook.send(text, username=player_name)
        except:
            pass

    def message_thread(self):
            global get_players
            for item in serverprocess.stdout:
                try:
                    item = item.decode('utf-8')[11:]
                    if item.startswith("[Server thread/INFO]: <") or item.startswith("[Server thread/INFO]: [Not Secure] <"):
                        item = "<".join(item.split("<")[1:])
                        player_name = item.split(">")[0]
                        text = ">".join(item.split(">")[1:])
                        if text.lstrip() == "_save\n":
                            self.save(player_name)
                            asyncio.run(self.server_send(f"[Server/Save] initiated by {player_name}"))
                        else:
                            asyncio.run(self.server_send(text, player_name))
                    elif item.startswith("[Server thread/INFO]: Saving the game"):
                        self.messages.append(('tellraw @a "[SERVER/SAVE] Saving Server . . ."', 0))
                        asyncio.run(self.server_send("[Server/Save] Saving Server . . ."))
                    elif item.startswith("[Server thread/INFO]: Saved the game"):
                        self.messages.append(('tellraw @a "[SERVER/SAVE] Server Saved"', 0))
                        asyncio.run(self.server_send("[Server/Save] Server Saved"))
                    elif "joined the game" in item:
                        get_players += 1
                        print("Player Joined!")
                        asyncio.run_coroutine_threadsafe(create_embed(), client.loop)
                        self.check_user(item)
                    elif "left the game" in item:
                        if get_players != 0:
                            get_players -= 1
                            print("Player Left!")
                            asyncio.run_coroutine_threadsafe(create_embed(), client.loop)
                    #         if item[22:].split(" left the game")[0] in self.login:
                    #             self.login.pop(item[22:].split(" left the game")[0])
                    # elif " logged in with entity id " in item:
                    #     item = item[22:]
                    #     name = "[".join(item.split("[")[:-1])
                    #     location = item.split("(")[-1].split(")")[0].replace(",", "")
                    #     self.poscache.update({name: location})
                    # elif "[Server thread/INFO]: Reset all scores " in item:
                    #     try:
                    #         name = item.split("[Server thread/INFO]: Reset all scores for ")[1][:-1]
                    #         location = self.login.pop(name)[1]
                    #     except KeyError:
                    #         print("[DEBUG: Message Thread KeyError]")
                    #         continue
                    #     self.login_cleanup(name)
                    #     self.messages.append((f'gamemode survival {name}\r\nexecute as {name} at {name} run tp {name} {location}', 0))
                    #     self.messages.append((f'tellraw {name} "Login Complete!"', 0))
                except Exception as e:
                    with open(r"/home/aoi/Documents/messagethreadError.txt", "w") as w:
                        w.write(f"{type(e)}\n\n{e}")

    def queue_thread(self):
        while self.messagethread.is_alive():
            try:
                messages = self.messages
                for message in messages:
                    try:
                        if type(message) == tuple:
                            print("Running command: " + message[0])
                            serverprocess.stdin.write(f"{message[0]}\r\n".encode())
                            if message[1] != 0:
                                serverprocess.stdin.write(f'tellraw @a "[SERVER/SAVE] initiated by {message[1]}"\r\n'.encode())
                        else:
                            serverprocess.stdin.write(f'tellraw @a "{message}"\r\n'.encode())
                        serverprocess.stdin.flush()

                        self.messages.pop(0)
                    except OSError:
                        print("[DEBUG: Queue Thread OSError]")
                    except ValueError:
                        print("[DEBUG: Queue Thread ValueError]")
                        break
                # messages = self.login
                # for user in messages:
                #     try:
                #         serverprocess.stdin.write(f'execute as {user} at {user} run tp {user} {messages[user][1]}\r\n'.encode())
                #         serverprocess.stdin.write(f'execute as @a[scores={{login={messages[user][0]}}}, name={user}] run scoreboard players reset {user}\r\n'.encode())
                #         serverprocess.stdin.flush()
                #     except OSError:
                #         print("[DEBUG: Queue Thread OSError]")
                #     except ValueError:
                #         print("[DEBUG: Queue Thread ValueError]")
                #         break
            except:
                import traceback
                with open("/home/aoi/Documents/Queue_Thread_Error.txt", "w") as w:
                    w.write(traceback.format_exc())
            time.sleep(0.01)
        self.messages = []
        asyncio.run_coroutine_threadsafe(stopsession(), client.loop)

    def receive(self, author_name, message):
        if self.messagethread.is_alive():
            message = "[" + author_name + "] " + message
            print("[DEBUG: DISC TO SERVER] " + message)
            if "\\" in message:
                message = "\\\\".join(message.split("\\"))
            if "\"" in message:
                message = "\\\"".join(message.split("\""))
            if "\n" in message:
                message = "\\n".join(message.split("\n"))
            self.messages.append(message)

    def stop(self):
        if self.messagethread.is_alive():
            self.messages.append(("stop", 0))

    def save(self, author):
        if self.messagethread.is_alive():
            self.messages.append(("save-all", author))

    def pardon(self, name):
        if self.messagethread.is_alive():
            self.messages.append((f"pardon {name}", 0))

    def check_key(self, key):
        with open("/home/aoi/Documents/serverconf/keys.cfg", "r") as k:
            for i in json.load(k):
                if key == i:
                    return True
        return False

    def create_key(self, name):
        from random import randrange

        while True:
            key = ""
            for i in range(0, 3):
                key = key + chr(randrange(65, 91)) + chr(randrange(97, 123))
            if self.check_key(key):
                continue
            break

        asyncio.run_coroutine_threadsafe(add_key(name, key), client.loop)

        self.messages.append((f"kick {name} For security reasons, please proceed to #minecraft-verification channel in the discord server and type this key: {key}", 0))
        self.messages.append((f"ban {name} For security reasons, please proceed to #minecraft-verification channel in the discord server and type this key: {key}", 0))

    def check_user(self, name):
        name = name[22:].split(" joined the game")[0]

        with open("/home/aoi/Documents/serverconf/whitelist.cfg", "r") as k:
            keys = json.load(k)

        if name in keys:
            # if keys[name][1] == None:
            #     self.messages.append(('tellraw {} [{{"text": "Warning! This account does not have any password.\\n\\nPlease check your discord\'s DMs to set your account\'s password.","color": "dark_red"}}]'.format(name), 0))
            #     return
            # self.messages.append((f"scoreboard players enable {name} login", 0))
            # self.login.update({name: [keys[name][1], self.get_location(name)]})
            # self.messages.append((f'gamemode spectator {name}\r\ntellraw {name} "Please enter your password using the following command\\n\\n/trigger login set <your_password_here>"', 0))
            pass
        else:
            self.create_key(name)

    def get_location(self, name):
        with open("/home/aoi/Documents/serverconf/login.cfg", "r") as k:
            keys = json.load(k)
        if not name in keys or keys[name][1] == True:
            location = self.poscache[name]
        else:
            location = keys[name][0]
        with open("/home/aoi/Documents/serverconf/login.cfg", "w") as k:
            keys.update({name: [location, False]})
            json.dump(keys, k)
        return location

    def login_cleanup(self, name):
        with open("/home/aoi/Documents/serverconf/login.cfg", "r") as k:
            keys = json.load(k)
        keys.update({name: [keys[name][0], True]})
        with open("/home/aoi/Documents/serverconf/login.cfg", "w") as k:
            json.dump(keys, k)

def check_author(id_author):
    if id_author == 413231303534837762:
        return True
    return False

def check_worker():
    for i in threading.enumerate():
        if i.name == "BACKUP_WORKER":
            return True
    return False

def help_embed():
    embed = discord.Embed(title="**List of commands**", description="These are the commands use to manage your minecraft server accounts")
    embed.colour = discord.Colour.blue()
    embed.add_field(name="**list**", value="Get the list of your verified accounts", inline=False)
    embed.add_field(name="**update**", value="Update your account's password. Do note, only numbers are allowed (0069 or 5.23 is also not allowed). Here is an example for this command:", inline=False)
    embed.add_field(name="\u200B", value="update John_Gwapo 9112001", inline=False)
    embed.add_field(name="**remove**", value="Remove an account from the server's whitelist. Here is an example for this command:", inline=False)
    embed.add_field(name="\u200B", value="remove John_Gwapo", inline=False)

    return embed

async def create_embed(Offline = False):
    print("Embed Creation")

    embed = discord.Embed(title="**Keith-Sama's Server**", description="***Java Vanilla 1.21.5***")
    if Offline:
        embed.colour = discord.Colour.dark_red()
        embed.add_field(name="**Status:**", value="Offline", inline=False)
    else:
        embed.colour = discord.Colour.green()
        embed.add_field(name="**Status:**", value="Online", inline=False)
    embed.add_field(name="**IP Address:**", value="play.eloquenceprojects.org", inline=False)
    if Offline:
        embed.add_field(name="**Online Players:**", value="N/A", inline=True)
    else:
        embed.add_field(name="**Online Players:**", value=str(get_players), inline=True)
    embed.add_field(name="**Time of last PLDT Bullshet encountered:**", value=last_lag, inline=True)

    try:
        print("Embed retrieving message")
        sender = await client.fetch_channel(848977639787855872)
        sender = await sender.fetch_message(1142156588547833957)
        print("Embed to edit")
        await sender.edit(embed=embed)
    except Exception as e:
        print(f"EMBED ERROR\n{e}")

async def command_delete(message):
    if not str(message.channel).startswith("Direct Message"):
        await message.channel.last_message.delete()

def log_internet():
    global last_lag
    if not sess_over:
        from datetime import datetime
        last_lag = datetime.now().strftime("%I:%M %p | %b %d, %Y")
        with open("/home/aoi/Documents/serverconf/net_log.cfg", "a") as w:
            w.write(f"\n{last_lag}")

with open("/home/aoi/Documents/serverconf/net_log.cfg", "r") as r:
    last_lag = r.read().split("\n")[-1]
get_players = 0
stop_var = False
sess_over = False
communicator = server_communication()

intents = discord.Intents.default()
intents.members = True
client = discord.Client(intents=intents)

@client.event
async def on_disconnect():
    log_internet()

@client.event
async def on_ready():
    print("Discord Linked!")

    await create_embed()

@client.event
async def on_message(message):
    if message.author == client.user or message.author.discriminator == "0000":
        return

    if message.content == "_stop":
        if check_author(message.author.id):
            global stop_var
            await command_delete(message)

            stop_var = True

            communicator.stop()

            return

    if message.content == "_restartserver":
        if check_author(message.author.id):
            await command_delete(message)

            communicator.stop()

            return

    if message.content == "_backup":
        if check_author(message.author.id):
            await command_delete(message)

            if check_worker():
                await message.channel.send("A worker is currently backing up the server")
                return

            def double_backup():
                from os import system
                system(r"cp -r '/home/aoi/Documents/Server 1.20.1/world' /home/aoi/Documents/ServerBackups")
            threading.Thread(target=double_backup, name="BACKUP_WORKER").start()

            return

    if message.content == "_save":
        await command_delete(message)

        communicator.save(message.author.name)

        await message.channel.send("[Server/Save] initiated by <@" + str(message.author.id) + ">")

        return

    if message.channel.id == 848778022915670026:
        sentmessage = message.content
        if "<@" in sentmessage and ">" in sentmessage:
            for item in message.guild.members:
                if f"<@{item.id}>" in sentmessage:
                    sentmessage = sentmessage.replace(f"<@{item.id}>",f"@{item.name}")
        if "<:" in sentmessage and ">" in sentmessage:
            for item in message.guild.emojis:
                if f"<:{item.name}:{item.id}>" in sentmessage:
                    sentmessage = sentmessage.replace(f"<:{item.name}:{item.id}>",f":{item.name}:")
        if sentmessage.lstrip() == '':
            return
        communicator.receive(message.author.display_name, sentmessage)
    elif message.channel.id == 1143282631203618906:
        if len(message.content) != 6:
            return

        player_name = None
        with open("/home/aoi/Documents/serverconf/keys.cfg", "r") as k:
            keys = json.load(k)
            for i in keys:
                if i == message.content:
                    player_name = keys[i]
                    break
        if player_name == None:
            return

        with open("/home/aoi/Documents/serverconf/whitelist.cfg", "r") as k:
            keys = json.load(k)

        keys.update({player_name: [message.author.id, None]})

        with open("/home/aoi/Documents/serverconf/whitelist.cfg", "w") as k:
            json.dump(keys, k)

        with open("/home/aoi/Documents/serverconf/keys.cfg", "r") as k:
            keys = json.load(k)

        keys.pop(message.content)

        with open("/home/aoi/Documents/serverconf/keys.cfg", "w") as k:
            json.dump(keys, k)

        communicator.pardon(player_name)

        await message.channel.send(f"Player `{player_name}` is verified!")

        if message.author.dm_channel == None:
            dmchannel = await message.author.create_dm()
            await dmchannel.send(embed=help_embed())
        else:
            dmchannel = message.author.dm_channel

        await dmchannel.send(f"Player `{player_name}` is linked to your discord!")
    elif not hasattr(message.channel, "guild"):
        if message.content == "list":
            with open("/home/aoi/Documents/serverconf/whitelist.cfg", "r") as k:
                keys = json.load(k)
            response = []
            for name in keys:
                if keys[name][0] == message.author.id:
                    response.append(name)
            if response == []:
                await message.channel.send("There are no accounts linked to this discord account.")
                return
            await message.channel.send("Here are your list of accounts\n\n" + "\n".join(response))
        if message.content.startswith("update"):
            try:
                text = message.content.split(" ")
                with open("/home/aoi/Documents/serverconf/whitelist.cfg", "r") as k:
                    keys = json.load(k)
                if not text[1] in keys or keys[text[1]][0] != message.author.id:
                    await message.channel.send(f"This account `{text[1]}` is not found")
                    return
                try:
                    if text[2].startswith("0"):
                        raise ValueError
                    pwd = int(text[2])
                except ValueError:
                    await message.channel.send('Wrong password format. Only numbers are allowed (0069 or 5.23 is also not allowed).')
                    return
                with open("/home/aoi/Documents/serverconf/whitelist.cfg", "w") as k:
                    keys.update({text[1]: [message.author.id, pwd]})
                    json.dump(keys, k)

                await message.channel.send(f"Password updated for {text[1]}")
            except IndexError:
                await message.channel.send("Incomplete command. Please refer to the first message.")
        if message.content.startswith("remove"):
            try:
                text = message.content.split(" ")
                with open("/home/aoi/Documents/serverconf/whitelist.cfg", "r") as k:
                    keys = json.load(k)
                if not text[1] in keys or keys[text[1]][0] != message.author.id:
                    await message.channel.send(f"This account `{text[1]}` is not found")
                    return
                keys.pop(text[1])
                with open("/home/aoi/Documents/serverconf/whitelist.cfg", "w") as k:
                    json.dump(keys, k)
                await message.channel.send(f"Account {text[1]} successfully removed!")
            except IndexError:
                await message.channel.send("Incomplete command. Please refer to the first message.")

async def add_key(name, key):
    with open("/home/aoi/Documents/serverconf/keys.cfg", "r") as k:
        keys = json.load(k)

    keys.update({key: name})

    with open("/home/aoi/Documents/serverconf/keys.cfg", "w") as k:
        json.dump(keys, k)

async def stopsession():
    global sess_over
    try:
        sess_over = True
        await create_embed(True)
        await client.close()
    except RuntimeError:
        pass

print("To loop")

while communicator.messagethread.is_alive():
    try:
        client.run("MTE0MTA2ODUwMDI3ODk3NjczMg.GECgVY.uZJ3JsQpBeLY_3Z1SPR4rlXCLgJkcx4BXn3U3Q")
    except ClientConnectorError:
        print("Not Connnected! Retrying")
    log_internet()

print("Ended")

if not stop_var:
    print("Restarting")
    import os
    subprocess.Popen(f"python3 '{os.path.abspath(__file__)}'", start_new_session=True, shell = True)
