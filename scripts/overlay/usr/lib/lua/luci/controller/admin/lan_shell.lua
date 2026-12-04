-- Amministrazione > Remote Shell: telnet / SSH root sulla LAN.
-- Impostazioni nella sezione remote_shell di /etc/config/administration: al boot TP-Link ricostruisce
-- /etc/config solo con le config del suo default-config, un file nuovo (lan_shell) verrebbe scartato.
-- Aggiunto al firmware stock: non fa parte di TP-Link. Il servizio è /etc/init.d/lan_shell.
module("luci.controller.admin.lan_shell", package.seeall)

local uci   = require "luci.model.uci"
local ctl   = require "luci.model.controller"
local nixio = require "nixio"

local CFG, SEC = "administration", "remote_shell"
local RESERVED = { [53] = true, [80] = true, [443] = true, [20001] = true }  -- dns, web, Tether
local KEY_RE = { "^ssh%-rsa [%w+/]+=* ?", "^ssh%-dss [%w+/]+=* ?", "^ecdsa%-sha2%-nistp%d+ [%w+/]+=* ?" }

local function onoff(v) return v == "on" and "on" or "off" end

local function cursor()
	local c = uci.cursor()
	if not c:get(CFG, SEC) then c:section(CFG, "remote_shell", SEC, {}) end
	return c
end

local function read()
	local c = cursor()
	local keys = c:get(CFG, SEC, "ssh_key") or {}
	if type(keys) == "string" then keys = { keys } end
	return {
		telnet           = onoff(c:get(CFG, SEC, "telnet")),
		ssh              = onoff(c:get(CFG, SEC, "ssh")),
		ssh_port         = c:get(CFG, SEC, "ssh_port") or "22",
		ssh_password     = onoff(c:get(CFG, SEC, "ssh_password")),
		ssh_password_set = (c:get(CFG, SEC, "ssh_pwhash") or "") ~= "" and "yes" or "no",
		ssh_keys         = table.concat(keys, "\n"),
	}
end

local function valid_key(k)
	for _, re in ipairs(KEY_RE) do if k:match(re) then return true end end
	return false
end

local function run_read(cmd)
	local p = io.popen(cmd); local out = p:read("*a"); p:close(); return out
end

local function hash_password(pw)
	-- password su stdin (-P 0), mai sulla riga di comando (sarebbe visibile in ps)
	local tmp = "/tmp/.lan_shell_hash"
	local p = io.popen("cryptpw -m sha256 -P 0 > " .. tmp, "w"); p:write(pw); p:close()
	local f = io.open(tmp); local h = f and f:read("*l"); if f then f:close() end
	os.remove(tmp)
	return h and h:match("^%$5%$") and h or nil
end

local function ensure_hostkey(c)
	-- host key generata una volta e salvata nella config (finisce su flash con le altre):
	-- così non cambia a ogni riavvio
	if (c:get(CFG, SEC, "ssh_hostkey") or "") ~= "" then return true end
	local tmp = "/tmp/.lan_shell_hostkey"
	os.remove(tmp)
	run_read("dropbearkey -t rsa -s 2048 -f " .. tmp .. " 2>/dev/null")
	local f = io.open(tmp, "rb"); if not f then return false end
	local raw = f:read("*a"); f:close(); os.remove(tmp)
	c:set(CFG, SEC, "ssh_hostkey", nixio.bin.b64encode(raw))
	return true
end

local function write(form)
	local c = cursor()
	local telnet, ssh = onoff(form.telnet), onoff(form.ssh)
	c:set(CFG, SEC, "telnet", telnet)
	c:set(CFG, SEC, "ssh", ssh)

	if ssh == "on" then
		local port = tonumber(form.ssh_port or "")
		if not port or port ~= math.floor(port) or port < 1 or port > 65535 or RESERVED[port]
			or (port == 23 and telnet == "on") then
			return false, "invalid ssh port"
		end

		local keys = {}
		for line in (form.ssh_keys or ""):gmatch("[^\r\n]+") do
			line = line:match("^%s*(.-)%s*$")
			if line ~= "" then
				if not valid_key(line) then return false, "invalid ssh key" end
				keys[#keys + 1] = line
			end
		end

		local pw = form.ssh_new_password or ""
		if pw ~= "" then
			if #pw < 8 or #pw > 64 or pw:find("[%c]") then return false, "invalid ssh password" end
			local h = hash_password(pw)
			if not h then return false, "ssh password hash failed" end
			c:set(CFG, SEC, "ssh_pwhash", h)
		end

		local pwauth = onoff(form.ssh_password)
		if pwauth == "on" and (c:get(CFG, SEC, "ssh_pwhash") or "") == "" then
			return false, "ssh password not set"
		end
		if pwauth == "off" and #keys == 0 then return false, "no ssh login method" end
		if not ensure_hostkey(c) then return false, "ssh host key generation failed" end

		c:set(CFG, SEC, "ssh_port", tostring(port))
		c:set(CFG, SEC, "ssh_password", pwauth)
		c:delete(CFG, SEC, "ssh_key")
		if #keys > 0 then c:set_list(CFG, SEC, "ssh_key", keys) end
	end

	c:commit(CFG)  -- il cursor TP-Link salva anche su flash (user-config)
	os.execute("/etc/init.d/lan_shell restart >/dev/null 2>&1")
	return read()
end

local dispatch_tbl = {
	settings = {
		read  = { cb = read },
		write = { cb = write },
	},
}

function dispatch(http_form)
	return ctl.dispatch(dispatch_tbl, http_form)
end

function _index()
	return ctl._index(dispatch)
end

function index()
	entry({ "admin", "lan_shell" }, call("_index")).leaf = true
end
