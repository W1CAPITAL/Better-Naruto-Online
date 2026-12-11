/**
 * Facebook Login Helper
 * 通用的 Facebook 登录辅助函数
 * 可被所有版本的 login.php 引用
 * 
 * 依赖：
 * - GSY.util.getUrlParam (来自 oas.common.js)
 * - gameInfo 全局变量
 * - GAME_CODE, GAME_LANG 全局变量
 */

// ====================================
// 1. gamecode 和下载地址的映射配置
// ====================================
var FB_LOGIN_DOWNLOAD_URL_MAP = {
    // Legend Online 系列
    'loar': 'https://loar.creaction-network.com/',
    'lotr': 'https://lotr.creaction-network.com/',
    'lobr': 'https://lobr.creaction-network.com/',
    'lopl': 'https://lopl.creaction-network.com/',
    'lode': 'https://lode.creaction-network.com/',
    'loes': 'https://loes.creaction-network.com/',
    'lorpt': 'https://lorpt.creaction-network.com/',
    'lortr': 'https://lortr.creaction-network.com/',
    
    // Naruto Online 系列
    'narutofr': 'https://naruto.narutowebgame.com/fr',
    'narutode': 'https://naruto.narutowebgame.com/de',
    'narutopl': 'https://naruto.narutowebgame.com/pl',
    'narutoen': 'https://naruto.narutowebgame.com/en',
    'narutoes': 'https://naruto.narutowebgame.com/es',
    'narutopt': 'https://naruto.narutowebgame.com/pt'
};

// ====================================
// 2. 多语言文案配置
// ====================================
var FB_LOGIN_I18N = {
    updateMessages: {
        'zh': '请升级登录器以使用Facebook登录',
        'en': 'Please update the mini-client to continue using Facebook login',
        'de': 'Bitte aktualisieren Sie den Mini-Client für Facebook-Login',
        'fr': 'Veuillez mettre à jour le mini-client pour utiliser la connexion Facebook',
        'es': 'Actualice el mini-cliente para usar el inicio de sesión de Facebook',
        'pt': 'Atualize o mini-cliente para usar o login do Facebook',
        'pl': 'Zaktualizuj mini-klient, aby korzystać z logowania przez Facebook',
        'tr': 'Facebook girişini kullanmak için mini istemciyi güncelleyin',
        'ar': 'يرجى تحديث العميل المصغر لاستخدام تسجيل الدخول عبر Facebook'
    },
    confirmButtonText: {
        'zh': '立即升级',
        'en': 'Update Now',
        'de': 'Jetzt aktualisieren',
        'fr': 'Mettre à jour maintenant',
        'es': 'Actualizar ahora',
        'pt': 'Atualizar agora',
        'pl': 'Zaktualizuj teraz',
        'tr': 'Şimdi Güncelle',
        'ar': 'تحديث الآن'
    },
    cancelButtonText: {
        'zh': '取消',
        'en': 'Cancel',
        'de': 'Abbrechen',
        'fr': 'Annuler',
        'es': 'Cancelar',
        'pt': 'Cancelar',
        'pl': 'Anuluj',
        'tr': 'İptal',
        'ar': 'إلغاء'
    }
};

// ====================================
// 3. 显示 Facebook 升级提示对话框
// ====================================
/**
 * 显示自定义的 Facebook 升级提示对话框
 * @param {string} message - 提示消息
 * @param {string} confirmText - 确认按钮文本
 * @param {string} cancelText - 取消按钮文本
 * @param {function} onConfirm - 确认回调函数
 * @param {function} onCancel - 取消回调函数
 */
function showFacebookUpdateModal(message, confirmText, cancelText, onConfirm, onCancel) {
    // 确保 DOM 已加载
    if (document.readyState === 'loading') {
        document.addEventListener('DOMContentLoaded', function() {
            showFacebookUpdateModal(message, confirmText, cancelText, onConfirm, onCancel);
        });
        return;
    }
    
    var modal = document.getElementById('fb-update-modal');
    var messageEl = document.getElementById('fb-modal-message');
    var confirmBtn = document.getElementById('fb-modal-confirm');
    var cancelBtn = document.getElementById('fb-modal-cancel');
    
    // 如果 modal 不存在，动态创建
    if (!modal) {
        createFacebookUpdateModal();
        modal = document.getElementById('fb-update-modal');
        messageEl = document.getElementById('fb-modal-message');
        confirmBtn = document.getElementById('fb-modal-confirm');
        cancelBtn = document.getElementById('fb-modal-cancel');
    }
    
    // 设置文本
    messageEl.textContent = message;
    confirmBtn.textContent = confirmText;
    cancelBtn.textContent = cancelText;
    
    // 显示对话框
    modal.classList.add('active');
    
    // 确认按钮点击事件
    var confirmHandler = function() {
        modal.classList.remove('active');
        confirmBtn.removeEventListener('click', confirmHandler);
        cancelBtn.removeEventListener('click', cancelHandler);
        if (onConfirm) onConfirm();
    };
    
    // 取消按钮点击事件
    var cancelHandler = function() {
        modal.classList.remove('active');
        confirmBtn.removeEventListener('click', confirmHandler);
        cancelBtn.removeEventListener('click', cancelHandler);
        if (onCancel) onCancel();
    };
    
    // 绑定事件
    confirmBtn.addEventListener('click', confirmHandler);
    cancelBtn.addEventListener('click', cancelHandler);
    
    // 点击遮罩层关闭
    modal.addEventListener('click', function(e) {
        if (e.target === modal) {
            cancelHandler();
        }
    });
}

// ====================================
// 4. 动态创建对话框 HTML
// ====================================
/**
 * 动态创建 Facebook 升级提示对话框的 HTML 结构
 */
function createFacebookUpdateModal() {
    var html = 
        '<div class="fb-update-modal-overlay" id="fb-update-modal">' +
            '<div class="fb-update-modal">' +
                '<div class="fb-update-modal-body">' +
                    '<p class="fb-update-modal-message" id="fb-modal-message"></p>' +
                '</div>' +
                '<div class="fb-update-modal-footer">' +
                    '<button class="fb-update-modal-btn fb-update-modal-btn-secondary" id="fb-modal-cancel">Cancel</button>' +
                    '<button class="fb-update-modal-btn fb-update-modal-btn-primary" id="fb-modal-confirm">Update Now</button>' +
                '</div>' +
            '</div>' +
        '</div>';
    
    // 插入到 body 末尾
    document.body.insertAdjacentHTML('beforeend', html);
}

// ====================================
// 5. 打开 Facebook 登录页面（主函数）
// ====================================
/**
 * 打开 Facebook 登录页面
 * 调用游戏盒子注册的 WINIE_LoginFacebook 方法
 * 如果方法不存在，显示升级提示对话框
 */
function openFacebookLoginPage() {
    try {
        // 获取当前页面的参数
        var gameId = GSY.util.getUrlParam('gameid') || GAME_CODE;
        var lang = GSY.util.getUrlParam('lg') || GAME_LANG;
        var version = GSY.util.getUrlParam('version');
        var scheme = GSY.util.getUrlParam('scheme');
        
        var static_host =  'https://gamebox3.creaction-network.com/gamebox/2.4.1/';
        speicalGameCode = ['loar', 'lotr', 'lobr', 'lopl', 'lode', 'loes', 'lorpt', 'lortr'];
        if (speicalGameCode.includes(gameId)) {
            static_host = 'https://gamebox3.creaction-network.com/gamebox/2.4.1/';
        } else {
            static_host = 'https://gamebox3.narutowebgame.com/gamebox/2.4.1/';
        }
        // 构建 FB 登录页面的 URL
        var fbLoginUrl = static_host + 'template/fb_login.php?gameid=' + gameId + '&lg=' + lang;
        if (version) {
            fbLoginUrl += '&version=' + version;
        }
        if (scheme) {
            fbLoginUrl += '&scheme=' + encodeURIComponent(scheme);
        }
        
        // 检查游戏盒子方法是否存在
        // 使用更安全的检测方式，避免 ReferenceError
        var loginMethod = null;
        
        // 1. 检查 window.external（盒子方法的标准位置）
        if (window.external && typeof window.external.WINIE_LoginFacebook === 'function') {
            loginMethod = function() { window.external.WINIE_LoginFacebook(fbLoginUrl); };
        }
        // 2. 检查 window 对象
        else if (typeof window.WINIE_LoginFacebook === 'function') {
            loginMethod = function() { window.WINIE_LoginFacebook(fbLoginUrl); };
        }
        // 3. 尝试检查全局作用域（需要 try-catch 保护）
        else {
            try {
                if (typeof WINIE_LoginFacebook === 'function') {
                    loginMethod = function() { WINIE_LoginFacebook(fbLoginUrl); };
                }
            } catch (e) {
                // WINIE_LoginFacebook not in global scope
            }
        }
        
        // 执行登录或显示升级提示
        if (loginMethod) {
            loginMethod();
        } else {
            // 显示升级提示对话框
            showUpdateDialog(gameId, lang);
        }
    } catch (e) {
        // 出错时也显示升级提示
        var gameId = GSY.util.getUrlParam('gameid') || GAME_CODE;
        var lang = GSY.util.getUrlParam('lg') || GAME_LANG;
        showUpdateDialog(gameId, lang);
    }
}

// ====================================
// 6. 显示升级对话框（内部函数）
// ====================================
/**
 * 显示升级提示对话框
 * @param {string} gameId - 游戏代码
 * @param {string} lang - 语言代码
 */
function showUpdateDialog(gameId, lang) {
    // 获取当前语言的简写（如 'en-en' -> 'en'）
    var currentLang = lang ? lang.split('-')[0] : 'en';
    
    // 获取多语言文案
    var updateMsg = FB_LOGIN_I18N.updateMessages[currentLang] || FB_LOGIN_I18N.updateMessages['en'];
    var confirmText = FB_LOGIN_I18N.confirmButtonText[currentLang] || FB_LOGIN_I18N.confirmButtonText['en'];
    var cancelText = FB_LOGIN_I18N.cancelButtonText[currentLang] || FB_LOGIN_I18N.cancelButtonText['en'];
    
    // 获取下载地址
    var downloadUrl = FB_LOGIN_DOWNLOAD_URL_MAP[gameId];
    
    // 显示自定义对话框
    showFacebookUpdateModal(
        updateMsg,
        confirmText,
        cancelText,
        function() {
            // 用户点击"立即升级"
            // 如果配置了下载地址，跳转
            if (downloadUrl) {
                // 调用游戏盒子注册的WINIE_openSystemBrowser方法
                // window.external.WINIE_openSystemBrowser(downloadUrl);
                window.location.href = downloadUrl;
            }
        },
        function() {
            // 用户点击"取消"
        }
    );
}

// ====================================
// 7. 工具函数：添加下载地址映射
// ====================================
/**
 * 添加或更新下载地址映射
 * @param {string} gameCode - 游戏代码
 * @param {string} downloadUrl - 下载地址
 */
function addFacebookLoginDownloadUrl(gameCode, downloadUrl) {
    FB_LOGIN_DOWNLOAD_URL_MAP[gameCode] = downloadUrl;
}

/**
 * 批量添加下载地址映射
 * @param {Object} urlMap - 映射对象 {gameCode: downloadUrl, ...}
 */
function addFacebookLoginDownloadUrls(urlMap) {
    for (var key in urlMap) {
        if (urlMap.hasOwnProperty(key)) {
            FB_LOGIN_DOWNLOAD_URL_MAP[key] = urlMap[key];
        }
    }
}
