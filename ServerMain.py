import threading, subprocess, asyncio, sys, time, json, os
from datetime import datetime, timedelta
from types import FunctionType

sys.path.append(r"/home/aoi/Documents/lib")

import discord
from aiohttp.client_exceptions import ClientConnectorError

__WORKING_DIRECTORY__ = os.path.dirname(os.path.abspath(__file__))


MINECRAFT_VERSION = "Java Vanilla 26.4.1"


class WriteLock:
    def __init__(self) -> None:
        self.condition = threading.Condition(threading.Lock())
        self.writing = False

    def __enter__(self):
        self.condition.acquire()
        while self.writing:
            self.condition.wait()
        self.writing = True
    
    def __exit__(self, exc_type, exc_value, traceback):
        self.writing = False
        self.condition.notify()
        self.condition.release()

    # Wait if backup is on
    async def waitBackup(self):
        while self.condition.acquire(blocking=False):
            await asyncio.sleep(0.3)
        self.writing = True

class ServerCommunication:
    def __init__(self):
        self.webhook: discord.Webhook = discord.Webhook.partial(1018730456860065853,'ff9cqgo8AHb1HRBr7eoBlGFXuw-djbw3Hdp7QaFY6HHlCd-Oe-I4f4R48Lyda1Zs86MY', adapter=discord.RequestsWebhookAdapter())
        self.messages = []
        self.backupLock = WriteLock()
        self.savingLock = threading.Condition(threading.Lock())
        self.message_thread = threading.Thread(target=self.messageThread, daemon=True)
        self.message_thread.start()
        threading.Thread(target=self.queueThread, daemon=True).start()
        threading.Thread(target=self.backupThread, daemon=True).start()

    async def sendServer(self, text, player_name = None):
        try:
            if not player_name:
                await self.webhook.send(text, username="Minccraft Message Bot", avatar_url=r"https://cdn.discordapp.com/avatars/1141068500278976732/e0ee5705ed984d71862bc078ffef415c.webp?size=80")
            else:
                await self.webhook.send(text, username=player_name)
        except:
            pass

    def messageThread(self):
            global get_players
            for item in serverprocess.stdout:
                try:
                    item = item.decode('utf-8')[11:]
                    if item.startswith("[Server thread/INFO]: <") or item.startswith("[Server thread/INFO]: [Not Secure] <"):
                        item = "<".join(item.split("<")[1:])
                        player_name = item.split(">")[0]
                        text = ">".join(item.split(">")[1:])
                        asyncio.run(self.sendServer(text, player_name))
                    elif item.startswith("[Server thread/INFO]: System chat: Saved the game"):
                        with self.savingLock:
                            self.savingLock.notify_all()
                    elif "joined the game" in item:
                        get_players += 1
                        print("Player Joined!")
                        asyncio.run_coroutine_threadsafe(createEmbed(), client.loop)
                        self.checkUser(item)
                    elif "left the game" in item:
                        if get_players != 0:
                            get_players -= 1
                            print("Player Left!")
                            asyncio.run_coroutine_threadsafe(createEmbed(), client.loop)
                        # player_name = item[22:].split(" ")[0]
                        # time_left = time.time()
                        # try:
                        #     if whitelist_players[player_name][1] != 0 and time_left - whitelist_players[player_name][1] >= 120:
                        #         whitelist_players[player_name][1] = time_left - 120
                        #         updateWhitelist()
                        # except KeyError:
                        #     print(f"[ERROR] KeyError while adding 3-min window to {player_name}")
                    elif "has made the advancement" in item or "has reached the goal" in item or "has completed the challenge" in item:
                        messageParts = item[35:].split(" ")
                        message = f"**{messageParts[0]}** " + " ".join(messageParts[1:])

                        async def achievementMessage(message: str):
                            channel = client.get_channel(848778022915670026)
                            if not channel:
                                channel = await client.fetch_channel(848778022915670026)
                            await channel.send(embed=messageEmbed(
                                title="Player Milestone!",
                                description=message,
                                colour=discord.Colour.gold()
                            ))

                        asyncio.run_coroutine_threadsafe(achievementMessage(message), client.loop)
                except Exception as e:
                    createError("Message Thread Error")

    def queueThread(self):
        while self.message_thread.is_alive():
            try:
                while len(self.messages):
                    message = self.messages[0]
                    try:
                        if type(message) == tuple:
                            if len(message) == 3 and type(message[1]) == float and message[1] - whitelist_players[message[2]][1] < 300:
                                self.messages.pop(0)
                                continue
                            elif len(message) == 3 and message[0].startswith("ban"):
                                serverprocess.stdin.write(f"kick{message[0][3:]}\r\n".encode())
                            print("Running command: " + message[0])
                            serverprocess.stdin.write(f"{message[0]}\r\n".encode())
                            if len(message) > 1 and isinstance(message[1], FunctionType):
                                message[1]()
                        else:
                            serverprocess.stdin.write(f'tellraw @a "{message}"\r\n'.encode())
                        serverprocess.stdin.flush()

                        self.messages.pop(0)
                    except OSError:
                        print("[DEBUG: Queue Thread OSError]")
                    except KeyError:
                        print("[DEBUG: Queue Thread KeyError]")
                        self.messages.pop(0)
                    except ValueError:
                        print("[DEBUG: Queue Thread ValueError]")
                        break
            except:
                createError("Queue Thread Error")
            time.sleep(0.01)
        self.messages = []
        asyncio.run_coroutine_threadsafe(stopsession(), client.loop)

    def backupThread(self):
        try:
            from zipfile import ZipFile, ZIP_DEFLATED
            backupPath = os.path.join(__WORKING_DIRECTORY__, "backups")
            tempPath = os.path.join(backupPath, "temp.zip")
            worldPath = os.path.join(__WORKING_DIRECTORY__, "server", "world")
            lastBackup = None

            if os.path.exists(tempPath):
                os.remove(tempPath)

            def absFileDate(date: datetime):
                return os.path.join(backupPath, date.strftime("%y-%m-%d.zip"))

            date = datetime.now()
            date.replace(hour=0, minute=0, second=0, microsecond=0)

            for i in range(0, 7):
                if os.path.exists(absFileDate(date)):
                    lastBackup = date
                    break
                date -= timedelta(days=1)

            while self.message_thread.is_alive():
                date = datetime.now()
                date.replace(hour=0, minute=0, second=0, microsecond=0)

                if not lastBackup or lastBackup < date - timedelta(days=7):
                    with self.backupLock:
                        self.messages.append(("save-off",))
                        with self.savingLock:
                            self.messages.append(("save-all",))
                            self.savingLock.wait()

                        with ZipFile(tempPath, 'w', compression = ZIP_DEFLATED) as zip:
                            for dir in os.walk(worldPath):
                                relFolder = os.path.relpath(dir[0], worldPath)
                                for i in dir[2]:
                                    if "DistantHorizons" in i:
                                        continue
                                    zip.write(
                                        os.path.join(dir[0], i),
                                        os.path.join(relFolder, i)
                                    )
                                for i in dir[1]:
                                    zip.mkdir(os.path.join(relFolder, i))

                        self.messages.append(("save-on",))

                        os.rename(tempPath, absFileDate(date))
                        lastBackup = date
                
                time.sleep(86400)
        except:
            createError("Backup Scheduler Error")

    def receive(self, author_name, message):
        if self.message_thread.is_alive():
            message = "[" + author_name + "] " + message
            print("[DEBUG: DISC TO SERVER] " + message)
            if "\\" in message:
                message = "\\\\".join(message.split("\\"))
            if "\"" in message:
                message = "\\\"".join(message.split("\""))
            if "\n" in message:
                message = "\\n".join(message.split("\n"))
            self.messages.append(message)

    async def stop(self):
        if self.message_thread.is_alive():
            await self.backupLock.waitBackup()
            self.messages.append(("stop",))

    def pardon(self, name):
        def updateWhitelistTime():
            whitelist_players[name][1] = time.time()
            updateWhitelist()

        if self.message_thread.is_alive():
            self.messages.append((f"pardon {name}", updateWhitelistTime))

    def removeUser(self, player_name: str):
        whitelist_players.pop(player_name)
        communicator.disconnect(player_name)
        updateWhitelist()

        if self.message_thread.is_alive():
            self.messages.append((f"pardon {player_name}",))

    def disconnect(self, player_name: str):
        if self.message_thread.is_alive():
            try:
                whitelist_players[player_name][1] = 0
                self.messages.append((f"kick {player_name} Oops, Amazing!",))
                updateWhitelist()
            except KeyError:
                self.messages.append((f"kick {player_name} Oops, Amazing!",))
                print(f"[ERROR] KeyError while disconnecting {player_name}. Likely called after removeUser")
            return True
        return False

    def checkKey(self, key):
        for i in verification_keys:
            if key == i:
                return True
        return False

    def createKey(self, name):
        from random import randrange

        while True:
            key = ""
            for i in range(0, 3):
                key = key + chr(randrange(65, 91)) + chr(randrange(97, 123))
            if self.checkKey(key):
                continue
            break

        verification_keys.update({key: name})
        updateKeys()

        self.messages.append((f"kick {name} For security reasons, please proceed to #minecraft-verification channel in the discord server and type this key: {key}",))
        self.messages.append((f"ban {name} For security reasons, please proceed to #minecraft-verification channel in the discord server and type this key: {key}",))

    def checkUser(self, name):
        name = name[35:].split(" joined the game")[0]
        try:
            if name in whitelist_players:
                async def noticeMessage(message: discord.Embed):
                    user = client.get_user(whitelist_players[name][0])
                    if not user:
                        user = await client.fetch_user(whitelist_players[name][0])
                        if not user:
                            print(f"User #{whitelist_players[name][0]} not found")
                            return
                    dm_channel = user.dm_channel
                    if not dm_channel:
                        dm_channel = await user.create_dm()
                    await dm_channel.send(embed=message)

                if time.time() - whitelist_players[name][1] >= 300:
                    self.messages.append((f"ban {name} Before logging in, please check your DMs in discord.", time.time(), name))
                    asyncio.run_coroutine_threadsafe(noticeMessage(
                        messageEmbed(
                            (f"`connect {name}`", "", False),
                            ("\u200B", "To view all available commands, use `help`", False),
                            title=f"Are you trying to connect as *{name}*?",
                            description=f"If so, type here the following command to whitelist your account to the server for 5 mins:"
                        )
                    ), client.loop)
                else:
                    asyncio.run_coroutine_threadsafe(noticeMessage(
                        messageEmbed(
                            (f"`disconnect {name}`", "", False),
                            ("\u200B", "To view all available commands, use `help`", False),
                            title=f"Did you just join the server as *{name}*?",
                            description=f"If this is not you, you can type here the following command to disconnect the user:"
                        )
                    ), client.loop)
                    whitelist_players[name][1] = 0
                    updateWhitelist()
            else:
                self.createKey(name)
        except KeyError:
            print("[ERROR] KeyError at communicator.checkUser")

def checkAuthor(id_author):
    if id_author == 413231303534837762:
        return True
    return False

def messageEmbed(
    *fields: tuple[str, str, bool],
    title: str | None = None,
    description: str | None = None,
    colour: discord.Colour | None = None
) -> discord.Embed:
    embed = discord.Embed(title=title if title else discord.embeds.EmptyEmbed, description=description if description else discord.embeds.EmptyEmbed)
    embed.colour = colour if colour else discord.Colour.blue()

    for i in fields:
        embed.add_field(name=i[0], value=i[1], inline=i[2])

    return embed

def helpEmbed():
    return messageEmbed(
        ("**list**", "Get the list of your verified accounts", False),
        ("**connect**", "Allow player to connect for 5 mins", False),
        ("\u200B", "`connect John_Gwapo`", False),
        ("**disconnect**", "Kick player from server", False),
        ("\u200B", "`disconnect John_Gwapo`", False),
        ("**remove**", "Remove an account from the server's whitelist.", False),
        ("\u200B", "`remove John_Gwapo`", False),
        title="List of commands",
        description="These are the commands use to manage your minecraft server accounts",
    )

async def createEmbed(Offline = False):
    print("Embed Creation")

    embed = discord.Embed(title="Keith-Sama's Server", description=f"***{MINECRAFT_VERSION}***")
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

async def commandDelete(message):
    if not str(message.channel).startswith("Direct Message"):
        await message.channel.last_message.delete()

def logInternet():
    global last_lag
    if not sess_over:
        from datetime import datetime
        last_lag = datetime.now().strftime("%I:%M %p | %b %d, %Y")
        with open(os.path.join(__WORKING_DIRECTORY__, "logs", "net_log.log"), "a") as w:
            w.write(f"\n{last_lag}")

def createError(fileName: str):
    import traceback
    fileName = datetime.now().strftime("[%Y-%m-%d %H-%M-%S]") + f" {fileName}"
    currentName = f"{fileName}.log"
    currentIndex = 0

    while True:
        try:
            path = os.path.join(__WORKING_DIRECTORY__, "logs", currentName)
            with open(path, 'x') as fp:
                fp.write(traceback.format_exc())
            print(f"An error has occurred!\n\nLog File: {path}")
            break
        except FileExistsError:
            currentIndex += 1
            currentName = f"{fileName} {currentIndex}.log"

verification_lock = WriteLock()
whitelist_lock = WriteLock()

def updateKeys():
    with verification_lock:
        with open(os.path.join(__WORKING_DIRECTORY__, "server", "keys.cfg"), "w") as fp:
            json.dump(verification_keys, fp)

def updateWhitelist():
    with whitelist_lock:
        with open(os.path.join(__WORKING_DIRECTORY__, "configs", "whitelist.cfg"), "w") as fp:
            json.dump(whitelist_players, fp)

if __name__ == '__main__':
    try:
        with open(os.path.join(__WORKING_DIRECTORY__, "server", "keys.cfg"), "r") as fp:
            verification_keys = json.load(fp)
    except FileNotFoundError as e:
        verification_keys = {}
        updateKeys()

    try:
        with open(os.path.join(__WORKING_DIRECTORY__, "configs", "whitelist.cfg"), "r") as fp:
            whitelist_players = json.load(fp)
    except FileNotFoundError as e:
        whitelist_players = {}
        updateWhitelist()

    with open(os.path.join(__WORKING_DIRECTORY__, "logs", "net_log.log"), "r") as r:
        last_lag = r.read().split("\n")[-1]
 
    serverprocess = subprocess.Popen(os.path.join(__WORKING_DIRECTORY__, "server", "Run.sh"), stdout=subprocess.PIPE, stdin=subprocess.PIPE, shell=True, cwd=os.path.join(__WORKING_DIRECTORY__, "server"))

    for items in serverprocess.stdout:
        items = str(items)
        items = items[2:-5]
        if items[33:].startswith("Done ("):
            break

    print("Server Initialized")

    get_players = 0
    stop_var = False
    sess_over = False
    communicator = ServerCommunication()

    intents = discord.Intents.default()
    intents.members = True
    client = discord.Client(intents=intents)

    @client.event
    async def on_disconnect():
        logInternet()

    @client.event
    async def on_ready():
        print("Discord Linked!")
        await createEmbed()

    @client.event
    async def on_message(message: discord.Message):
        if message.author == client.user or message.author.discriminator == "0000":
            return

        if message.content == "_stop":
            if checkAuthor(message.author.id):
                global stop_var
                await commandDelete(message)

                stop_var = True

                await communicator.stop()

                return

        if message.content == "_restartserver":
            if checkAuthor(message.author.id):
                await commandDelete(message)

                await communicator.stop()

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
            for i in verification_keys:
                if i == message.content:
                    player_name = verification_keys[i]
                    break
            
            if player_name == None:
                return

            whitelist_players.update({player_name: [message.author.id, 0]})

            updateWhitelist()

            verification_keys.pop(message.content)

            updateKeys()

            communicator.pardon(player_name)

            await message.channel.send(embed=messageEmbed(title="Verification complete", description=f"Player **{player_name}** is verified!\n\nYou may now enter the server"))

            if message.author.dm_channel == None:
                dmchannel = await message.author.create_dm()
                await dmchannel.send(embed=helpEmbed())
            else:
                dmchannel = message.author.dm_channel

            await dmchannel.send(embed=messageEmbed(title="Player linked", description=f"Player **{player_name}** is linked to your discord!"))
        elif not hasattr(message.channel, "guild"):
            def isNotFound(player):
                return not player in whitelist_players or whitelist_players[player][0] != message.author.id

            messageArguments = message.content.split(" ")
            messageCommand = messageArguments[0].lower()

            if messageCommand == "list":
                response = []
                for name in whitelist_players:
                    if whitelist_players[name][0] == message.author.id:
                        response.append(name)
                if response == []:
                    await message.channel.send(embed=messageEmbed(description="You do not have verified accounts linked to your discord account.", colour=discord.Colour.orange()))
                    return
                await message.channel.send(embed=messageEmbed(title="Your verified accounts", description="\n".join(response)))
            elif messageCommand == "remove":
                try:
                    player = messageArguments[1]
                    if isNotFound(player):
                        await message.channel.send(embed=messageEmbed(description=f"Player **{player}** is not found", colour=discord.Colour.red()))
                        return
                    communicator.removeUser(player)
                    await message.channel.send(embed=messageEmbed(description=f"Account **{player}** successfully removed!"))
                except IndexError:
                    await message.channel.send(embed=messageEmbed(description="Missing player name. Type `help` to check for the command", colour=discord.Colour.red()))
            elif messageCommand == "disconnect":
                try:
                    player = messageArguments[1]
                    if isNotFound(player):
                        await message.channel.send(embed=messageEmbed(description=f"Player **{player}** is not found", colour=discord.Colour.red()))
                        return
                    communicator.disconnect(player)
                    await message.channel.send(embed=messageEmbed(description=f"Disconnection request for **{player}** processed!"))
                except IndexError:
                    await message.channel.send(embed=messageEmbed(description="Missing player name. Type `help` to check for the command", colour=discord.Colour.red()))
            elif messageCommand == "connect":
                try:
                    player = messageArguments[1]
                    if isNotFound(player):
                        await message.channel.send(embed=messageEmbed(description=f"Player **{player}** is not found", colour=discord.Colour.red()))
                        return
                    communicator.pardon(player)
                    await message.channel.send(embed=messageEmbed(description=f"**{player}** now has a 5-minute window to join the server!"))
                except IndexError:
                    await message.channel.send(embed=messageEmbed(description="Missing player name. Type `help` to check for the command", colour=discord.Colour.red()))
            elif messageCommand == "help":
                await message.channel.send(embed=helpEmbed())
            else:
                await message.channel.send(embed=messageEmbed(description="Command not found. Type `help` to check for the command", colour=discord.Colour.red()))

    async def stopsession():
        global sess_over
        try:
            sess_over = True
            await createEmbed(True)
            await client.close()
        except RuntimeError:
            pass

    print("To loop")

    while communicator.message_thread.is_alive():
        try:
            client.run("MTE0MTA2ODUwMDI3ODk3NjczMg.GECgVY.uZJ3JsQpBeLY_3Z1SPR4rlXCLgJkcx4BXn3U3Q")
        except ClientConnectorError:
            print("Not Connnected! Retrying")
        logInternet()

    print("Ended")

    if stop_var:
        print("Exiting Gracefully")
        os.system('tmux send-keys -t "pythonMinecraft:0" C-m "exit" C-m')
    else:
        print("Restarting")
        os.system(f'tmux send-keys -t "pythonMinecraft:0" C-m "python3 {os.path.abspath(__file__)}" C-m')
