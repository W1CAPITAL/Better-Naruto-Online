/*
 * OAS Javascript Library
 *
 * Before use "mail.ru" login please inlude lib : <script type="text/javascript" src="//connect.mail.ru/js/loader.js"></script>
 *
 */

$(document).ready(function () {
    // Run
    OAS_GAMES_JS.main();
})

var OAS_GAMES_JS = {
    // facebook api
    facebook: {},
    google: {},
    tool: {

        _p: function (data) {
            if (window.console) window.console.info(data);
        },

        ajaxRequest: function (url, callback, errorCallback, timeoutMs) {
            if (url == null || url.length == 0) {
                alert('ajaxRequest: url is null');
                return;
            }
            if (url.indexOf('?') > -1) {
                url += "&callback=?";
            }
            else {
                url += "?callback=?";
            }

            var done = false;
            var timeout = (typeof timeoutMs === 'number' && timeoutMs > 0) ? timeoutMs : 15000;
            var timer = setTimeout(function () {
                if (done) {
                    return;
                }
                done = true;
                OAS_GAMES_JS.tool._p({'ajaxRequest': 'timeout', 'url': url, 'timeout': timeout});
                if (typeof errorCallback === 'function') {
                    errorCallback({type: 'timeout', message: 'Request timeout'});
                }
            }, timeout);

            $.getJSON(url, function (data) {
                if (done) {
                    return;
                }
                done = true;
                clearTimeout(timer);
                callback(data);
            }).fail(function (jqXHR, textStatus, errorThrown) {
                if (done) {
                    return;
                }
                done = true;
                clearTimeout(timer);
                OAS_GAMES_JS.tool._p({
                    'ajaxRequest': 'fail',
                    'url': url,
                    'textStatus': textStatus,
                    'errorThrown': errorThrown
                });
                if (typeof errorCallback === 'function') {
                    errorCallback({
                        type: 'network',
                        message: textStatus || 'network error',
                        detail: errorThrown || ''
                    });
                }
            });
        },
        getCookie: function (c_name) {
            var i, x, y;
            var ARRcookies = document.cookie.split(";");
            for (i = 0; i < ARRcookies.length; i++) {
                x = ARRcookies[i].substr(0, ARRcookies[i].indexOf("="));
                y = ARRcookies[i].substr(ARRcookies[i].indexOf("=") + 1);
                x = x.replace(/^\s+|\s+$/g, "");
                if (x == c_name) {
                    return unescape(y);
                }
            }
        },
        setCookie: function (c_name, value, exdays) {
            var exdate = new Date();
            exdate.setDate(exdate.getDate() + exdays);
            var c_value = escape(value) + ((exdays == null) ? "" : "; expires=" + exdate.toUTCString());
            document.cookie = c_name + "=" + c_value + ';path=/; domain=.oasgames.com';
        }
    },
    main: function () {
        // sns init
        OAS_GAMES_JS.facebook.init();
        // OAS_GAMES_JS.google.init();

        // init params
        if (typeof(OAS_PASSPORT_HOST) != 'undefined') {
            OAS_GAMES_JS.params.passportHost = OAS_PASSPORT_HOST;
        }

        if (typeof(OAS_MAILRU_APP_ID) != 'undefined') {
            OAS_GAMES_JS.params.mailruAppID = OAS_MAILRU_APP_ID;
        }

        if (typeof(OAS_MAILRU_PRIVATE_KEY) != 'undefined') {
            OAS_GAMES_JS.params.mailruPriKey = OAS_MAILRU_PRIVATE_KEY;
        }

        OAS_GAMES_JS.mailru.init();

    },
    commonLogin: {
        loginWindow: null,
        loginCallback: null,
        udfCbFun: null,
        loginMsg: null
    },
    params: {
        passportHost: 'passport.narutowebgame.com',
        mailruAppID: '741750',
        mailruPriKey: '79230f7841749c1c64a58d95553029dd'
    }
};


//--- Facebook combine ---

OAS_GAMES_JS.facebook.init = function () {

    if (typeof(FB) != 'undefined') {
        return;
    }

    // init app id,can be defined by set variable: FB_APP_ID
    OAS_GAMES_JS_facebookAppId = '528596217154255';
    if (typeof(FB_APP_ID) != 'undefined' && FB_APP_ID.length > 0) {
        OAS_GAMES_JS_facebookAppId = FB_APP_ID;
    }

    // init sdk language ,can be defined by set variable: FB_APP_LANGUAGE
    var fbLang = 'en_US';
    if (typeof(FB_APP_LANGUAGE) != 'undefined') {
        if (FB_APP_LANGUAGE.length > 0) fbLang = FB_APP_LANGUAGE;
    }

    window.fbAsyncInit = function () {
        FB.init({
            appId: OAS_GAMES_JS_facebookAppId,
            autoLogAppEvents: true,
            xfbml: true,
            version: 'v2.11'
        });
    };

    // Load the SDK Asynchronously
    (function (d) {
        var js, id = 'facebook-jssdk', ref = d.getElementsByTagName('script')[0];
        if (d.getElementById(id)) {
            return;
        }
        js = d.createElement('script');
        js.id = id;
        js.async = true;
        js.src = "//connect.facebook.net/" + fbLang + "/sdk.js";
        ref.parentNode.insertBefore(js, ref);
    }(document));
};

/**
 * 使用已有的 Facebook Access Token 进行登录
 * 该方法供游戏盒子客户端通过 scheme 调起后使用
 * 
 * @param {string} accessToken - Facebook Access Token
 * @param {object} options - 配置选项（可选）
 * @param {string} options.fail - 失败提示文案，默认为 'Fail to connect with facebook'
 * @param {function} loginCallback - 登录成功的回调函数（可选，默认使用 GSY.gamebox.FBloginCallback）
 * 
 * 使用示例：
 *   // 基本用法（使用默认回调）
 *   OAS_GAMES_JS.facebook.loginWithToken('EAAFg7FZA8w...');
 * 
 *   // 使用自定义配置
 *   OAS_GAMES_JS.facebook.loginWithToken('EAAFg7FZA8w...', {
 *       fail: 'Facebook登录失败'
 *   });
 * 
 *   // 使用自定义回调
 *   OAS_GAMES_JS.facebook.loginWithToken('EAAFg7FZA8w...', {}, function(data) {
 *       console.log('登录成功:', data);
 *   });
 */
OAS_GAMES_JS.facebook.loginWithToken = function(accessToken, options, loginCallback) {
    // 参数处理
    options = options || {};
    var failMessage = options.fail || 'Fail to connect with facebook';
    
    // 日志记录
    OAS_GAMES_JS.tool._p({
        'action': 'facebook.loginWithToken', 
        'tokenLength': accessToken ? accessToken.length : 0
    });
    
    // 参数验证
    if (!accessToken || typeof accessToken !== 'string' || accessToken.length < 10) {
        var errorMsg = 'Invalid Facebook access token';
        OAS_GAMES_JS.tool._p({'error': errorMsg, 'token': accessToken});
        alert(errorMsg);
        return false;
    }
    
    // 后端回调处理
    var ucCallback = function (data) {
        if (data.status == 'ok') {
            OAS_GAMES_JS.tool._p({'uc': 'login success', 'data': data});
            
            // 使用指定的回调函数，或使用默认的 GSY.gamebox.FBloginCallback
            if (typeof(loginCallback) === 'function') {
                loginCallback(data);
            }
            else if (typeof(GSY) !== 'undefined' && 
                     typeof(GSY.gamebox) !== 'undefined' && 
                     typeof(GSY.gamebox.FBloginCallback) === 'function') {
                // 使用标准的 FB 登录回调流程
                GSY.gamebox.FBloginCallback(data);
            }
            else {
                // 降级处理：直接重定向
                var reHref = window.top.location.href;
                if (reHref.indexOf('?') > -1) {
                    reHref += "&fbfirst=";
                }
                else {
                    reHref += "?fbfirst=";
                }
                reHref += data.val.fbfirst;
                window.top.location.href = reHref;
            }
        }
        else {
            OAS_GAMES_JS.tool._p({'uc': 'login fail', 'data': data});
            var failDetail = failMessage + '!';
            if (data && data.err_msg) {
                failDetail += '\n[' + (data.err_code || '') + '] ' + data.err_msg;
            }
            alert(failDetail);
        }
    };

    var ucErrorCallback = function (err) {
        OAS_GAMES_JS.tool._p({'uc': 'login request error', 'error': err});
        var tip = failMessage + '!';
        if (err && err.type === 'timeout') {
            tip += '\n[timeout] Passport request timeout, please retry.';
        } else if (err && err.message) {
            tip += '\n[network] ' + err.message;
            if (err.detail) {
                tip += ' (' + err.detail + ')';
            }
        } else {
            tip += '\n[network] Fail to connect passport.';
        }
        alert(tip);
    };

    // 调用后端验证接口
    var ucFbLogin = "//passport.narutowebgame.com/index.php?m=fbAPILogin&access_token="[REDACTED]'ok') {

            if (typeof(loginCallBack) != 'undefined') {

                loginCallBack(data);
            }
            else {

                var reHref = window.top.location.href;

                if (reHref.indexOf('?') > -1) {
                    reHref += "&fbfirst=";
                }
                else {
                    reHref += "?fbfirst=";
                }
                reHref += data.val.fbfirst;
                window.top.location.href = reHref;
            }
        }
        else {
            OAS_GAMES_JS.tool._p({'uc': 'login fail', 'data': data});
            var failDetail = message.fail + '!';
            if (data && data.err_msg) {
                failDetail += '\n[' + (data.err_code || '') + '] ' + data.err_msg;
            }
            alert(failDetail);
        }
    };

    var ucErrorCallback = function (err) {
        OAS_GAMES_JS.tool._p({'uc': 'login request error', 'error': err});
        var tip = message.fail + '!';
        if (err && err.type === 'timeout') {
            tip += '\n[timeout] Passport request timeout, please retry.';
        } else if (err && err.message) {
            tip += '\n[network] ' + err.message;
            if (err.detail) {
                tip += ' (' + err.detail + ')';
            }
        } else {
            tip += '\n[network] Fail to connect passport.';
        }
        alert(tip);
    };

    var fbCallback = function (response) {
        var ucFbLogin = "//passport.narutowebgame.com/index.php?m=fbAPILogin&access_token="[REDACTED]'narutowebgame.com';

    // Load the SDK Asynchronously
    (function (d) {
        var js, id = 'google-jssdk', ref = d.getElementsByTagName('script')[0];
        if (d.getElementById(id)) {
            return;
        }
        js = d.createElement('script');
        js.id = id;
        js.async = true;
        js.src = "https://apis.google.com/js/platform.js?onload=OAS_GAMES_JS_google_sdkInit";
        ref.parentNode.insertBefore(js, ref);
    }(document));
};

var OAS_GAMES_JS_google_sdkInit = function () {
    gapi.load('auth2', function () {
    });
};

OAS_GAMES_JS.google.login = function (message, loginCallBack) {

    var gCallbackSucc = function (token) {
        var ucGLogin = "//passport.narutowebgame.com/index.php?m=googleLogin&access_token="[REDACTED]"Error:\n" + error);
    };

    var ucCallback = function (data) {

        if (data.status == 'ok') {

            if (typeof(loginCallBack) != 'undefined') {

                loginCallBack(data);
            } else {

                var reHref = window.top.location.href;

                if (reHref.indexOf('?') > -1) {
                    reHref += "&fbfirst=";
                }
                else {
                    reHref += "?fbfirst=";
                }
                reHref += data.val.fbfirst;
                window.top.location.href = reHref;
            }
        }
        else {
            OAS_GAMES_JS.tool._p({'uc': 'login fail', 'data': data});
            alert(message.fail + '!');
        }
    };

    gapi.auth2.authorize({
        client_id: '684208335311.apps.googleusercontent.com',
        scope: 'email profile openid',
        response_type: 'id_token permission'
    }, function (response) {
        if (response.error) {
            // An error happened!
            console.log(response.error);
            gCallbackFail(response.error);
            return;
        }
        // The user authorized the application for the scopes requested.
        var accessToken = response.access_token;
        var idToken = response.id_token;
        // You can also now use gapi.client to perform authenticated requests.
        console.log("ID Token: "[REDACTED]"Access Token: "[REDACTED]'',
    loginWindow: null
};

OAS_GAMES_JS.twitter.login = function (message, cbfun) {
    OAS_GAMES_JS.twitter.loginMsg = message;
    OAS_GAMES_JS.twitter.udfCbFun = cbfun;
    var reqHost = window.location.host;
    var ucLoginUrl = '//passport.narutowebgame.com/index.php?a=twitter&m=startLogin&r_host=' + reqHost;
    OAS_GAMES_JS.twitter.loginWindow = window.open(ucLoginUrl, "TwitterLogin", "height=650,width=750,scrollbars=no,resizable=no");
};

OAS_GAMES_JS.twitter.loginCallback = function (loginKey, loginRes, fbfirst) {

    OAS_GAMES_JS.twitter.loginWindow.close();

    if (loginRes == 'ok') {

        if (typeof(OAS_GAMES_JS.twitter.udfCbFun) != 'undefined') {
            OAS_GAMES_JS.twitter.udfCbFun(loginKey, loginRes, fbfirst);
        }
        else {

            var reHref = window.top.location.href;

            if (reHref.indexOf('?') > -1) {
                reHref += "&fbfirst=";
            }
            else {
                reHref += "?fbfirst=";
            }
            reHref += fbfirst;
            window.top.location.href = reHref;
        }
    }
    else {
        alert(OAS_GAMES_JS.twitter.loginMsg.fail + '!');
    }

};

OAS_GAMES_JS.VK = {};
OAS_GAMES_JS.VK.login = function (message, cbfun) {
    OAS_GAMES_JS.commonLogin.loginMsg = message;
    OAS_GAMES_JS.commonLogin.udfCbFun = cbfun;
    var reqHost = window.location.host;
    var ucLoginUrl = '//' + OAS_GAMES_JS.params.passportHost + '/index.php?a=russiasns&m=showVKLoginPage&r_host=' + reqHost;

    OAS_GAMES_JS.commonLogin.loginWindow = window.open(ucLoginUrl, "VKLogin", "height=650,width=750,scrollbars=no,resizable=no");
};

OAS_GAMES_JS.commonLogin.loginCallback = function (loginKey, loginRes, fbfirst) {

    OAS_GAMES_JS.commonLogin.loginWindow.close();

    if (loginRes == 'ok') {

        if (OAS_GAMES_JS.commonLogin.udfCbFun != null) {
            OAS_GAMES_JS.commonLogin.udfCbFun(loginKey, loginRes, fbfirst);
        }
        else {

            var reHref = window.top.location.href;

            if (reHref.indexOf('?') > -1) {
                reHref += "&fbfirst=";
            }
            else {
                reHref += "?fbfirst=";
            }
            reHref += fbfirst;
            window.top.location.href = reHref;
        }
    }
    else {
        alert(OAS_GAMES_JS.commonLogin.loginMsg.fail + '!');
    }

};

OAS_GAMES_JS.OK = {};
OAS_GAMES_JS.OK.login = function (message, cbfun) {

    OAS_GAMES_JS.commonLogin.loginMsg = message;
    OAS_GAMES_JS.commonLogin.udfCbFun = cbfun;
    var reqHost = window.location.host;
    var ucLoginUrl = '//' + OAS_GAMES_JS.params.passportHost + '/index.php?a=russiasns&m=showOKLoginPage&r_host=' + reqHost;

    OAS_GAMES_JS.commonLogin.loginWindow = window.open(ucLoginUrl, "OKLogin", "height=650,width=750,scrollbars=no,resizable=no");
};

//
// ä½¿ç”¨mail.ruç™»å½•çš„è¯éœ€åœ¨æœ¬åº“å‰åŠ è½½ï¼š<script type="text/javascript" src="//connect.mail.ru/js/loader.js"></script>
//
OAS_GAMES_JS.mailru = {};
OAS_GAMES_JS.mailru.init = function () {

    if (typeof(mailru) == 'undefined') {
        return;
    }

    mailru.loader.require('api', function () {
        mailru.connect.init(OAS_GAMES_JS.params.mailruAppID, OAS_GAMES_JS.params.mailruPriKey);
    });

    OAS_GAMES_JS.mailru.eventListened = false;

};

OAS_GAMES_JS.mailru.login = function (message, loginCallBack) {

    var mailruCallbackSucc = function (sessionKey) {
        var ucGLoginUrl = "//" + OAS_GAMES_JS.params.passportHost + "/index.php?a=russiasns&m=mailruLogin&appid=" + OAS_GAMES_JS.params.mailruAppID + "&session_key=" + sessionKey;
        OAS_GAMES_JS.tool.ajaxRequest(ucGLoginUrl, ucCallback);
    };

    var ucCallback = function (data) {

        if (data.status == 'ok') {

            if (typeof(loginCallBack) != 'undefined') {
                loginCallBack(data);
            }
            else {

                var reHref = window.top.location.href;

                if (reHref.indexOf('?') > -1) {
                    reHref += "&fbfirst=";
                }
                else {
                    reHref += "?fbfirst=";
                }
                reHref += data.val.fbfirst;
                window.top.location.href = reHref;
            }
        }
        else {
            OAS_GAMES_JS.tool._p({'uc': 'login fail', 'data': data});
            alert(message.fail + '!');
        }
    };

    if (OAS_GAMES_JS.mailru.eventListened == false) {
        OAS_GAMES_JS.mailru.eventListened = true;
        mailru.events.listen(mailru.connect.events.login, function (session) {
            OAS_GAMES_JS.tool._p(session);
            mailruCallbackSucc(session.session_key);
        });
    }

    mailru.connect.login(['widget', 'photos']);
};

OAS_GAMES_JS.Yahoo = {
    lang: 'en'
};
OAS_GAMES_JS.Yahoo.login = function (message, cbfun) {

    OAS_GAMES_JS.commonLogin.loginMsg = message;
    OAS_GAMES_JS.commonLogin.udfCbFun = cbfun;
    var reqHost = window.location.host;
    var ucLoginUrl = '//' + OAS_GAMES_JS.params.passportHost + '/index.php?a=yahoo&m=showLoginPage&r_host=' + reqHost + '&r_lang=' + OAS_GAMES_JS.Yahoo.lang;

    OAS_GAMES_JS.commonLogin.loginWindow = window.open(ucLoginUrl, "YahooLogin", "height=650,width=750,scrollbars=no,resizable=no");
};

OAS_GAMES_JS.Steam = {};
OAS_GAMES_JS.Steam.login = function (message, cbfun) {

    OAS_GAMES_JS.commonLogin.loginMsg = message;
    OAS_GAMES_JS.commonLogin.udfCbFun = cbfun;
    var reqHost = window.location.host;
    var ucLoginUrl = '//' + OAS_GAMES_JS.params.passportHost + '/index.php?a=steam&m=login&r_host=' + reqHost;

    OAS_GAMES_JS.commonLogin.loginWindow = window.open(ucLoginUrl, "SteamLogin", "height=690,width=1060,scrollbars=no,resizable=no");
};
