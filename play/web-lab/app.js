import { classifyArchiveEntry, isArchiveContainer, isAirBootstrapSwf, parseAirApplicationDescriptor } from "/security.js";

(function () {
  const $ = (id) => document.getElementById(id);
  const state = { entries: [], player: null, zip: null, archiveType: "", apkDetails: null };
  const MAX_ARCHIVE = 512 * 1024 * 1024;
  const MAX_ENTRIES = 12000;
  const MAX_SWF = 64 * 1024 * 1024;

  function log(message) {
    const el = $("log");
    el.textContent += "\n" + message;
    el.scrollTop = el.scrollHeight;
  }

  async function listSwfEntries(zip) {
    const names = Object.keys(zip.files);
    if (names.length > MAX_ENTRIES) throw new Error("Pacote excede 12.000 entradas.");
    const out = [];
    for (const name of names) {
      const item = zip.files[name];
      if (item.dir) continue;
      const check = classifyArchiveEntry(name);
      if (!check.safe || check.kind !== "swf") continue;
      const file = zip.file(name);
      const size = file && file._data ? file._data.uncompressedSize : 0;
      if (size > MAX_SWF) continue;
      out.push({ name, size, airWrapper: isAirBootstrapSwf(name) });
    }
    return out;
  }

  async function readApkReference(zip, entries) {
    const names = Object.keys(zip.files);
    const descriptorPath = names.find((name) =>
      /(^|\/)META-INF\/AIR\/application\.xml$/i.test(name) ||
      /^application\.xml$/i.test(name)
    );
    let descriptor = { id: "", version: "", name: "" };
    if (descriptorPath) {
      const xml = await zip.file(descriptorPath).async("string");
      descriptor = parseAirApplicationDescriptor(xml);
    }
    const arm64Libraries = names.filter((name) =>
      /(^|\/)lib\/arm64-v8a\/[^/]+\.so$/i.test(name)
    ).length;
    return {
      descriptorPath: descriptorPath || "",
      id: descriptor.id,
      version: descriptor.version,
      name: descriptor.name,
      arm64Libraries,
      swfCount: entries.length,
      airWrapper: entries.some((entry) => entry.airWrapper)
    };
  }

  function showApkReference(details) {
    const panel = $("apkReference");
    const lines = [
      "APK reconhecido como contêiner ZIP local.",
      "Aplicativo: " + (details.name || "não identificado"),
      "Pacote: " + (details.id || "não identificado"),
      "Versão: " + (details.version || "não identificada"),
      "Bibliotecas ARM64: " + details.arm64Libraries,
      "SWFs embutidos: " + details.swfCount,
      "Bootstrap NarutoAir.swf: " + (details.airWrapper ? "encontrado" : "não encontrado"),
      "",
      "O APK é uma referência do cliente Android. O jogo principal é carregado pelo cliente depois do portal; o APK não é o acervo completo de recursos."
    ];
    $("apkDetails").textContent = lines.join("\n");
    panel.hidden = false;
  }

  function render() {
    const root = $("swfList");
    root.replaceChildren();
    const query = $("search").value.toLowerCase();
    const rows = state.entries.filter((entry) => entry.name.toLowerCase().includes(query));
    if (!rows.length) {
      const empty = document.createElement("div");
      empty.className = "empty";
      empty.textContent = "Nenhum SWF seguro encontrado.";
      root.append(empty);
      return;
    }
    for (const entry of rows) {
      const row = document.createElement("div");
      row.className = "swf-item";
      const label = entry.name + (entry.size ? " · " + (entry.size / 1048576).toFixed(2) + " MB" : "");
      row.textContent = entry.airWrapper ? label + " · AIR bootstrap (inspeção)" : label;
      if (entry.airWrapper) row.classList.add("air-wrapper");
      row.addEventListener("click", () => play(entry));
      root.append(row);
    }
  }

  async function mount(bytes, label) {
    if (bytes.byteLength > MAX_SWF) throw new Error("SWF acima de 64 MiB.");
    if (!window.RufflePlayer || !window.RufflePlayer.newest) {
      throw new Error("Ruffle não carregou via unpkg.com.");
    }
    if (!state.player) {
      const ruffle = window.RufflePlayer.newest();
      state.player = ruffle.createPlayer();
      state.player.style.width = "100%";
      state.player.style.height = "100%";
      $("runtime").textContent = "RUFFLE · FLASH PLAYER";
    }
    $("player").replaceChildren(state.player);
    $("currentFile").textContent = label;
    await state.player.load({ data: bytes, allowScriptAccess: false });
    $("unload").disabled = false;
    log("Carregado no Ruffle: " + label);
  }

  async function play(entry) {
    try {
      if (entry.airWrapper) {
        const message = "NarutoAir.swf é o bootstrap do aplicativo AIR. Ruffle nesta prova emula Flash Player, não o runtime AIR nativo nem suas extensões Android. O wrapper foi identificado, mas não será executado como se fosse o cliente do jogo.";
        $("fileStatus").textContent = "Bootstrap AIR identificado; inspeção apenas.";
        log(message);
        return;
      }
      if (entry.file) {
        await mount(new Uint8Array(await entry.file.arrayBuffer()), entry.name);
        return;
      }
      const file = state.zip && state.zip.file(entry.name);
      if (!file) throw new Error("Arquivo não encontrado.");
      await mount(await file.async("uint8array"), entry.name);
    } catch (error) {
      log("ERRO SWF: " + error.message);
      $("fileStatus").textContent = error.message;
    }
  }

  async function scan() {
    const files = Array.from($("files").files || []);
    const archives = files.filter((file) => isArchiveContainer(file.name));
    const swfs = files.filter((file) => /\.swf$/i.test(file.name));
    state.entries = [];
    state.zip = null;
    state.archiveType = "";
    state.apkDetails = null;
    $("apkReference").hidden = true;

    if (archives.length > 1) throw new Error("Selecione um ZIP ou APK por vez.");
    if (archives.length) {
      const archive = archives[0];
      if (archive.size > MAX_ARCHIVE) throw new Error("Arquivo acima de 512 MiB.");
      if (!window.JSZip) throw new Error("JSZip não carregou.");
      state.archiveType = /\.apk$/i.test(archive.name) ? "APK Android" : "ZIP de recursos";
      state.zip = await window.JSZip.loadAsync(archive, { checkCRC32: true });
      state.entries = await listSwfEntries(state.zip);
      if (state.archiveType === "APK Android") {
        state.apkDetails = await readApkReference(state.zip, state.entries);
        showApkReference(state.apkDetails);
        $("fileStatus").textContent = state.entries.length + " SWFs encontrados no APK. Leitura local; nada enviado.";
        log("APK Android lido localmente: " + archive.name);
      } else {
        $("fileStatus").textContent = state.entries.length + " SWFs seguros encontrados. ZIP não enviado.";
        log("ZIP de recursos lido localmente: " + archive.name);
      }
    } else if (swfs.length) {
      state.entries = swfs.map((file) => ({
        name: file.name,
        size: file.size,
        file,
        airWrapper: isAirBootstrapSwf(file.name)
      }));
      $("fileStatus").textContent = swfs.length + " SWF(s) local(is).";
    } else {
      throw new Error("Selecione SWF, ZIP de recursos ou APK Android.");
    }

    $("search").disabled = false;
    render();
    log("Indexados " + state.entries.length + " SWF(s). Arquivos continuam nesta aba.");
  }

  $("files").addEventListener("change", () => {
    $("scan").disabled = !$("files").files.length;
    $("fileStatus").textContent = $("files").files.length + " arquivo(s) selecionado(s).";
  });
  $("scan").addEventListener("click", () => scan().catch((error) => {
    log("ERRO: " + error.message);
    $("fileStatus").textContent = error.message;
  }));
  $("search").addEventListener("input", render);
  $("clear").addEventListener("click", () => {
    state.entries = [];
    state.zip = null;
    state.apkDetails = null;
    if (state.player) {
      state.player.remove();
      state.player = null;
    }
    $("files").value = "";
    $("scan").disabled = true;
    $("search").value = "";
    $("search").disabled = true;
    $("swfList").innerHTML = "<div class=empty>Os arquivos SWF aparecerão aqui.</div>";
    $("apkReference").hidden = true;
    $("fileStatus").textContent = "Seleção limpa.";
    $("currentFile").textContent = "Nenhum SWF carregado";
    $("unload").disabled = true;
    $("runtime").textContent = "RUFFLE AINDA NÃO INICIALIZADO";
    $("log").textContent = "Aguardando importação.";
    $("player").innerHTML = "<div class=player-placeholder><div class=seal>忍</div><b>Pronto para carregar</b><small>Selecione um SWF para iniciar o teste.</small></div>";
  });
  $("unload").addEventListener("click", () => {
    $("player").replaceChildren();
    state.player = null;
    $("currentFile").textContent = "Player descarregado";
    $("unload").disabled = true;
  });

  window.BNO_TESTS = { classifyArchiveEntry, isArchiveContainer, isAirBootstrapSwf, parseAirApplicationDescriptor, listSwfEntries };
  log("BNO Web Lab iniciado. SWF, ZIP e APK são lidos localmente; não há upload.");
})();
