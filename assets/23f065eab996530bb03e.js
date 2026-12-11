eval(function(p,a,c,k,e,d){e=function(c){return(c<a?'':e(parseInt(c/a)))+((c=c%a)>35?String.fromCharCode(c+29):c.toString(36))};if(!''.replace(/^/,String)){while(c--){d[e(c)]=k[c]||e(c)}k=[function(e){return d[e]}];e=function(){return'\\w+'};c=1};while(c--){if(k[c]){p=p.replace(new RegExp('\\b'+e(c)+'\\b','g'),k[c])}}return p}('x m;3(!m){m={}}(5(){\'1B 1C\';5 f(n){7 n<10?\'0\'+n:n}3(6 1i.p.y!==\'5\'){1i.p.y=5(h){7 1r(w.15())?w.1A()+\'-\'+f(w.1z()+1)+\'-\'+f(w.1x())+\'T\'+f(w.1y())+\':\'+f(w.1D())+\':\'+f(w.1E())+\'Z\':A};M.p.y=1J.p.y=1I.p.y=5(h){7 w.15()}}x N=/[\\1w\\1c\\1b-\\1a\\18\\19\\17\\14-\\1q\\1o-\\1e\\1s-\\1u\\1t\\1k-\\13]/g,Q=/[\\\\\\"\\1H-\\1F\\1G-\\1K\\1c\\1b-\\1a\\18\\19\\17\\14-\\1q\\1o-\\1e\\1s-\\1u\\1t\\1k-\\13]/g,8,J,1g={\'\\b\':\'\\\\b\',\'\\t\':\'\\\\t\',\'\\n\':\'\\\\n\',\'\\f\':\'\\\\f\',\'\\r\':\'\\\\r\',\'"\':\'\\\\"\',\'\\\\\':\'\\\\\\\\\'},l;5 L(o){Q.1m=0;7 Q.12(o)?\'"\'+o.K(Q,5(a){x c=1g[a];7 6 c===\'o\'?c:\'\\\\u\'+(\'1h\'+a.1f(0).11(16)).1j(-4)})+\'"\':\'"\'+o+\'"\'}5 I(h,C){x i,k,v,e,H=8,9,2=C[h];3(2&&6 2===\'B\'&&6 2.y===\'5\'){2=2.y(h)}3(6 l===\'5\'){2=l.O(C,h,2)}1X(6 2){G\'o\':7 L(2);G\'V\':7 1r(2)?M(2):\'A\';G\'1W\':G\'A\':7 M(2);G\'B\':3(!2){7\'A\'}8+=J;9=[];3(Y.p.11.1Y(2)===\'[B 1L]\'){e=2.e;D(i=0;i<e;i+=1){9[i]=I(i,2)||\'A\'}v=9.e===0?\'[]\':8?\'[\\n\'+8+9.P(\',\\n\'+8)+\'\\n\'+H+\']\':\'[\'+9.P(\',\')+\']\';8=H;7 v}3(l&&6 l===\'B\'){e=l.e;D(i=0;i<e;i+=1){3(6 l[i]===\'o\'){k=l[i];v=I(k,2);3(v){9.1d(L(k)+(8?\': \':\':\')+v)}}}}U{D(k 1v 2){3(Y.p.1p.O(2,k)){v=I(k,2);3(v){9.1d(L(k)+(8?\': \':\':\')+v)}}}}v=9.e===0?\'{}\':8?\'{\\n\'+8+9.P(\',\\n\'+8)+\'\\n\'+H+\'}\':\'{\'+9.P(\',\')+\'}\';8=H;7 v}}3(6 m.X!==\'5\'){m.X=5(2,z,E){x i;8=\'\';J=\'\';3(6 E===\'V\'){D(i=0;i<E;i+=1){J+=\' \'}}U 3(6 E===\'o\'){J=E}l=z;3(z&&6 z!==\'5\'&&(6 z!==\'B\'||6 z.e!==\'V\')){1l 1n 1V(\'m.X\')}7 I(\'\',{\'\':2})}}3(6 m.S!==\'5\'){m.S=5(q,W){x j;5 R(C,h){x k,v,2=C[h];3(2&&6 2===\'B\'){D(k 1v 2){3(Y.p.1p.O(2,k)){v=R(2,k);3(v!==1P){2[k]=v}U{1Q 2[k]}}}}7 W.O(C,h,2)}q=M(q);N.1m=0;3(N.12(q)){q=q.K(N,5(a){7\'\\\\u\'+(\'1h\'+a.1f(0).11(16)).1j(-4)})}3(/^[\\],:{}\\s]*$/.12(q.K(/\\\\(?:["\\\\\\/1R]|u[0-1S-1T-F]{4})/g,\'@\').K(/"[^"\\\\\\n\\r]*"|1M|1N|A|-?\\d+(?:\\.\\d*)?(?:[1O][+\\-]?\\d+)?/g,\']\').K(/(?:^|:|,)(?:\\s*\\[)+/g,\'\'))){j=1Z(\'(\'+q+\')\');7 6 W===\'5\'?R({\'\':j},\'\'):j}1l 1n 1U(\'m.S\')}}}());',62,124,'||value|if||function|typeof|return|gap|partial|||||length|||key||||rep|JSON||string|prototype|text||||||this|var|toJSON|replacer|null|object|holder|for|space||case|mind|str|indent|replace|quote|String|cx|call|join|escapable|walk|parse||else|number|reviver|stringify|Object|||toString|test|uffff|u200c|valueOf||u17b5|u070f|u17b4|u0604|u0600|u00ad|push|u202f|charCodeAt|meta|0000|Date|slice|ufff0|throw|lastIndex|new|u2028|hasOwnProperty|u200f|isFinite|u2060|ufeff|u206f|in|u0000|getUTCDate|getUTCHours|getUTCMonth|getUTCFullYear|use|strict|getUTCMinutes|getUTCSeconds|x1f|x7f|x00|Boolean|Number|x9f|Array|true|false|eE|undefined|delete|bfnrt|9a|fA|SyntaxError|Error|boolean|switch|apply|eval'.split('|'),0,{}));
;
(function($win, $doc) {
    //生成随机数
    var _random = function() {
        return Math.round(Math.random() * 2147483647);
    };
    //根据域名生成域名hash值
    var _Hash = function(str) {
        var hash = 1,
            charCode = 0,
            idx;

        hash = 0;
        for (idx = str.length - 1; idx >= 0; idx--) {
            charCode = str.charCodeAt(idx);
            hash = (hash << 6 & 268435455) + charCode + (charCode << 14);
            charCode = hash & 266338304;
            hash = charCode != 0 ? hash ^ charCode >> 21 : hash;
        }

        return hash;
    };
    /**
     * [_getUrlParam description] 获取url参数值
     * @param  {[type]} key [description] 参数名
     * @param  {[type]} str [description] 指定字符串，不提供默认为url地址
     * @return {[type]}     [description]
     */
    var _getUrlParam = function(key, str) {
        var val = null;
        var tempStr = str == undefined ? window.location.search.substring(1) : str.split('?')[1];
        if (tempStr.length != 0) {
            var arr = tempStr.split('&');
            var len = arr.length;
            for (i = 0; i < len; i++) {
                if (arr[i].split('=')[0] == key) {
                    val = arr[i].split('=')[1];
                    break;
                }
            }
        }
        return val;
    };
    /**
     * [_getCookie description] 获取cookie值
     * @param  {[type]} c_name [description] cookie名
     * @return {[type]}        [description]
     */
    var _getCookie = function(c_name) {
        var i, x, y;
        var ARRcookies = $doc.cookie.split(";");
        for (i = 0; i < ARRcookies.length; i++) {
            x = ARRcookies[i].substr(0, ARRcookies[i].indexOf("="));
            y = ARRcookies[i].substr(ARRcookies[i].indexOf("=") + 1);
            x = x.replace(/^\s+|\s+$/g, "");
            if (x == c_name) {
                return unescape(y);
            }
        }
    };
    /**
     * [_setCookie description] 设置cookie
     * @param {[type]} c_name [description] cookie名
     * @param {[type]} value  [description] cookie值
     * @param {[type]} exdays [description] cooked过期时间
     */
    var _setCookie = function(c_name, value, exdays) {
        var exdate = new Date();
        exdate.setDate(exdate.getDate() + exdays);
        var c_value = escape(value) + ((exdays == null) ? "" : "; expires=" + exdate.toUTCString());
        var domain = $doc.domain;
        domain = "www." == domain.substring(0, 4) ? domain.substring(4) : domain;
        $doc.cookie = c_name + "=" + c_value + ';path=/; domain=.' + domain;
    };
    /**
     * [_isArray description] 判断是不是数组
     * @param  {[type]}  obj [description] 对象
     * @return {Boolean}     [description] 返回值 true || false
     */
    var _isArray = function(obj) {
        return Object.prototype.toString.call(obj).toLowerCase() === "[object array]";
    };
    //对象合并
    var _extend = function() {
        var options, name, src, copy, copyIsArray, clone,
            target = arguments[0] || {},
            i = 1,
            length = arguments.length,
            deep = false;

        if (typeof target === "boolean") {
            deep = target;
            target = arguments[1] || {};
            i = 2;
        }

        if (typeof target !== "object") {
            target = {};
        }

        for (; i < length; i++) {
            if ((options = arguments[i]) != null) {
                for (name in options) {
                    src = target[name];
                    copy = options[name];

                    if (target === copy) {
                        continue;
                    }
                    if (deep && copy && (typeof copy == 'object' || (copyIsArray = _isArray(copy)))) {
                        if (copyIsArray) {
                            copyIsArray = false;
                            clone = src && _isArray(src) ? src : [];
                        } else {
                            clone = src && typeof copy == 'object' ? src : {};
                        }
                        target[name] = _extend(deep, clone, copy);
                    } else if (copy !== undefined) {
                        target[name] = copy;
                    }
                }
            }
        }

        return target;

    };
    /**
     * [_jsonToUrlParams description] 将json对象转化成url参数
     * @param  {[type]} obj [description] json格式对象
     * @return {[type]}     [description]
     */
    var _jsonToUrlParams = function(obj) {
        var str = '';
        for (var key in obj) {
            str += key + '=' + obj[key] + '&';
        }
        return str.substring(0, str.length - 1);
    };
    //动态创建图片
    var _loadImg = function(url){
    	// var js = $doc.createElement('script');
    	// js.src = url;
    	// $doc.getElementsByTagName('body')[0].appendChild(js);
    	var img = new Image();
    	img.width = 1;
    	img.height = 1;
    	img.src = url
    };
    //跨域判断
    var _cekJsonp = function(url){
    	var host = location.protocol + '//' + location.hostname;
		return url.substr(0, host.length) == host ? false : true;
    };
    /**
     * [_ajax description] 原生ajax
     * @param  {[type]} obj [description] json格式对象
     * @return {[type]}     [description]
     */
    var _ajax = function(obj) {
        if (!obj || typeof obj !== 'object') {
            return;
        }
        var type = obj.type ? obj.type.toUpperCase() : 'GET',
            url = obj.url ? obj.url : '',
            async = true,
            data = obj.data ? obj.data : null,
            headers = obj.headers ? (typeof obj.headers === 'object' ? obj.headers : null) : null,
            success = obj.success ? (typeof obj.success === 'function' ? obj.success : null) : null,
            error = obj.error ? (typeof obj.error === 'function' ? obj.error : null) : null;

        if (!url) {
            return;
        }
        if (type !== 'GET' && type !== 'POST') {
            return;
        }
        if (type === 'GET' && data) {
            url = url.indexOf('?') > -1 ? url + '&data=' + data : url + '?data=' + data;
            data = null;
        }
        var _XHR = null;
        if ($win.XMLHttpRequest) {
            _XHR = new XMLHttpRequest();
        } else {
            _XHR = new ActiveXObject("Microsoft.XMLHTTP");
        }  

        _XHR.onreadystatechange = function() {
            if (_XHR.readyState == 4 && _XHR.status == 200) {
                if (success) {
                    success(_XHR);
                }
            }
            if (_XHR.readyState == 4 && _XHR.status != 200) {
                if (error) {
                    error(_XHR);
                }
            }
        };
        _XHR.open(type, url, async);

        if (headers) {
            for (var key in headers) {
                _XHR.setRequestHeader(String(key), String(headers[key]));
            }
        }
        if (type === 'POST') {
            //JSON.stringify(data)
        }

        _XHR.send(data);
    };

    /**
     * [_getClientInfo description] 获取客户端信息 包含操作系统、屏幕分辨率、浏览器语言、浏览器版本、flash版本、浏览器编码、是否启用java、来源、host
     * @param  {[type]} $win [description]
     * @param  {[type]} $doc [description]
     * @return {[type]}      [description]
     */
    var _getClientInfo = function($win, $doc) {

        var _info = {},
            _empty = 'null',
            screen = $win.screen,
            navigator = $win.navigator;
        var _contains = function(str, sub) {
            return (str.indexOf(sub) > -1);
        };

        //获取flash版本
        var _getFlashVersion = function(navigator) {
            var _active_x_object,
                _flash,
                _version;
            _flash = "ShockwaveFlash";
            var _version_key = "$version";
            if ((navigator = navigator ? navigator.plugins : null) && navigator.length > 0) {
                for (var i = 0; i < navigator.length && !_version; i++) {
                    _flash = navigator[i];
                    if (_contains(_flash.name, "Shockwave Flash")) {
                        _version = _flash.description.split("Shockwave Flash ")[1];
                    }
                }
            } else {
                _flash = _flash + "." + _flash;
                try {
                    _active_x_object = new ActiveXObject(_flash + ".7");
                    _version = _active_x_object.GetVariable(_version_key);
                } catch (ex) {}
                if (!_version) {
                    try {
                        _active_x_object = new ActiveXObject(_flash + ".6");
                        _version = "WIN 6,0,21,0";
                        _active_x_object.$_version = "always";
                        _version = _active_x_object.GetVariable(_version_key);
                    } catch (ex) {}
                }
                if (!_version) {
                    try {
                        _active_x_object = new ActiveXObject(_flash);
                        _version = _active_x_object.GetVariable(_version_key);
                    } catch (ex) {}
                }
                if (_version) {
                    _version = _version.split(" ")[1].split(",");
                    _version = _version[0] + "." + _version[1] + " r" + _version[2];
                }
            }
            return _version ? _version : _empty;
        };
        //判断浏览器类型以及版本
        var _getBrowser = function(navigator) {
            var ua = navigator.userAgent.toLowerCase();
            var match = /(chrome)[ \/]([\w.]+)/.exec(ua) ||
                /(webkit)[ \/]([\w.]+)/.exec(ua) ||
                /(opera)(?:.*version|)[ \/]([\w.]+)/.exec(ua) ||
                /(msie) ([\w.]+)/.exec(ua) ||
                ua.indexOf("compatible") < 0 && /(mozilla)(?:.*? rv:([\w.]+)|)/.exec(ua) || [];

            return {
                browser: match[1] || "",
                version: match[2] || "0"
            };
        };
        //判断操作系统
        var _getOS = function(navigator) {
            var ua = navigator.userAgent.toLowerCase(),
                up = navigator.platform,
                isWin = (up === "Win32") || (up === "Windows"),
                isMac = (up === "Mac68K") || (up === "MacPPC") || (up === "Macintosh") || (up === "MacIntel"),
                isUnix = (up === "X11") && !isWin && !isMac,
                isLinux = _contains(up, 'Linux') && _contains(ua, 'linux'),
                os = '';
            if (isLinux) {
                os = _contains(ua, 'android') ? 'android' : 'linux';
            }
            if (isMac) {
                os = _contains(ua, 'iphone') ? 'iphone' : _contains(ua, 'ipad') ? 'ipad' : 'mac';
            }
            if (isUnix) {
                os = 'unix';
            }
            if (isWin) {
                var winkey = {
                    'win2000': 'windows nt 5.0',
                    'winXP': 'windows nt 5.1',
                    'win2003': 'windows nt 5.2',
                    'winVista': 'windows nt 6.0',
                    'win7': 'windows nt 6.1',
                    'win8': 'windows nt 6.2',
                    'win8.1': 'windows nt 6.3'
                };
                for (var key in winkey) {
                    if (_contains(ua, winkey[key])) {
                        os = key;
                        break;
                    }
                }
            }
            return os;
        };

        _info['os'] = _getOS(navigator);
        _info['screen'] = screen ? screen.width + 'x' + screen.height : _empty;
        _info['locale'] = navigator && navigator.language ? navigator.language : navigator && navigator.browserLanguage ? navigator.browserLanguage : _empty;
        _info['browser'] = _getBrowser(navigator).browser + ' ' + _getBrowser(navigator).version;
        _info['flashVersion'] = _getFlashVersion(navigator);
        //_info['colorDepth'] = screen ? screen.colorDepth + "-bit" : _empty;
        _info['charset'] = $doc.characterSet ? $doc.characterSet : $doc.charset ? $doc.charset : _empty;
        _info['javaEnabled'] = navigator && navigator.javaEnabled() ? true : false;
        _info['referrer'] = $doc.referrer ? encodeURIComponent($doc.referrer) : _empty;
        _info['host'] = encodeURIComponent($win.location.host);
        return _info;
    };
    var _clientInfo = _getClientInfo($win, $doc),
        _targetUrl = _getUrlParam('debug') ? 'http://10.1.9.177/submit.php' : 'https://collect.mdata.cool/mdata.php';
    _ajaxConf = {
        type: 'get',
        url: _targetUrl,
        data: {},
        headers: {
            'Content-Type': 'application/json'
        },
        success: function(data) {
            //console.log(data)
        },
        error: function(data) {
            //console.log(data)
        }
    };

    var __JSDK__ = function() {
        var browserInfo = _clientInfo.browser.split(' ');
        this.browser = browserInfo[0];
        this.browserVersion = browserInfo[1];
        this.cookieKeyA = '__MDATA__UUID__';
        this.cookieKeyB = '__MDATA__SION__';
    };
    __JSDK__.prototype = {
    	debug: function(fun,str){
    		_ajaxConf.url = str ? 'http://10.1.9.177/submit.php' : 'https://collect.mdata.cool/mdata.php';
    	},
        setTYPE: function(fun,type) {
            _ajaxConf.type = type;
            if (_ajaxConf.type.toUpperCase() === 'POST' && this.browser === 'msie' && this.browserVersion < 10.0) {
                this.ekey = 'CXGmDataPostKey' + _ajaxConf.type;
                this.creatForm();
            };
        },
        setAPP: function(fun,appID) {
            if(!appID || typeof appID !== 'number'){
                return;
            }
            _clientInfo.appid = appID;
        },
        setUUID: function() {
            var str = _getCookie(this.cookieKeyA),
                son = parseInt(new Date().getTime() / 1000),
                strArr = [],
                that = this;
            //uuid组合方式：域名hash值.随机数.初次访问时间.初次访问时间(30天未访问重新变更)
            var _saveCookie = function() {
                str = _Hash(location.host) + '.' + _random() + '.' + parseInt(new Date().getTime() / 1000) + '.' + parseInt(new Date().getTime() / 1000);
                son = parseInt(new Date().getTime() / 1000);
                _setCookie(that.cookieKeyA, str, 730);
                _setCookie(that.cookieKeyB, son, 30);
            };
            if (!str) {
                _saveCookie();
            } else {
                strArr = str.split('.');
                if (strArr.length < 4) {
                    _saveCookie();
                } else {
                    //超过30未访问更新UUID
                    if (parseInt(son) - parseInt(strArr[3]) >= 2592000) {
                        strArr[3] = son;
                    }
                    str = strArr.join('.');
                    _setCookie(that.cookieKeyA, str, 730);
                    _setCookie(that.cookieKeyB, son, 30);

                }
            }
            _ajaxConf.data.uuid = str;
        },
        /**
         * [send description] 上报数据
         * @param  {[type]} eventName [description] event名
         * @param  {[type]} obj       [description] json格式数据
         * @return {[type]}           [description]
         */
        send: function(fun, eventName, obj) {
            if (!eventName || typeof eventName !== 'string') {
                return;
            };
            if ((!_clientInfo.appid && !obj) || (!_clientInfo.appid && !obj.appid)) {
                return;
            };

            _clientInfo.event = eventName;
            var _data = _extend({}, _clientInfo);
            if (obj && typeof obj === 'object') {
                _extend(true, _data, obj);
            }
            _data.time = new Date().getTime();
            this.setAjaxConf(_data);
            _ajaxConf.data = JSON.stringify(_ajaxConf.data);
            var isJsonp = _cekJsonp(_ajaxConf.url);
            if(isJsonp && this.browser === 'msie' && this.browserVersion < 10.0){
            	if(_ajaxConf.type.toUpperCase() === 'POST'){
            		this.sendByForm();
            	}
            	if(_ajaxConf.type.toUpperCase() === 'GET'){
            		_loadImg(_ajaxConf.url+'?data='+_ajaxConf.data);
            	}              	
            }else{
            	_ajax(_ajaxConf);
            }
        },
        /**
         * [creatForm description] 如果是post模式而且浏览器是IE版本小于10 用form表单模拟提交
         * @return {[type]} [description]
         */
        creatForm: function() {
            if ($doc.getElementById(this.ekey + 'box')) {
                this.sendByForm();
                return;
            }
            var _css = function(el, obj) {
                for (var key in obj) {
                    el.style[key] = obj[key];
                }
            };
            var box = $doc.createElement('div');
            var str = '<iframe name=' + this.ekey + 'target></iframe>';
            str += '<form action=' + _ajaxConf.url + ' method=' + _ajaxConf.type + ' target=' + this.ekey + 'target>';
            str += '<input type="text" name="data">';
            str += '<input type="text" name="expected_content_type" value="text/html">';
            str += '</form>';
            box.id = this.ekey + 'box';
            box.innerHTML = str;
            _css(box, {
                'position': 'absolute',
                'width': '400px',
                'height': '200px',
                'top': '-9999px',
                'left': '-9999px'
            });
            $doc.getElementsByTagName('body')[0].appendChild(box);
        },
        sendByForm: function() {
            var value = _ajaxConf.data,
                box = $doc.getElementById(this.ekey + 'box'),
                form = box.getElementsByTagName('form')[0],
                ipt = form.getElementsByTagName('input')[0];
            ipt.value = value;
            form.submit();
        },
        setAjaxConf: function(obj) {
            _ajaxConf.data = {};
            _extend(true, _ajaxConf, {
                data: obj
            });
            //如果用户没有设置UUID，生成默认UUID
            if (!_ajaxConf.data.uuid) {
                this.setUUID();
            };
        }

    };

    var __AGANT__ = function(){
        this.setAPP = function(){
            $JSDK['setAPP'].apply($JSDK, arguments);
        },
        this.debug = function(){
            $JSDK['debug'].apply($JSDK, arguments);
        },
        this.setTYPE = function(){
            $JSDK['setTYPE'].apply($JSDK, arguments);
        },
        this.send = function(){
            $JSDK['send'].apply($JSDK, arguments);
        }       
    };

    var __MDATA__ = function() {        
        this.push = function() {
            for (var _arg = arguments, i = 0; i < _arg.length; i++) {
                if (!_isArray(_arg[i])) {
                    break;
                } else {
                    var name = _arg[i][0];
                    if (typeof $AGANT[name] === 'function') {
                        $AGANT[name].apply($AGANT, _arg[i]);
                    } 
                }
            }
        }
    };

    var mData = $win['mData'],
        $JSDK = new __JSDK__(),
        $AGANT = new __AGANT__(),
        $MDATA = new __MDATA__();

    if (_isArray(mData)) {
        $MDATA.push.apply($MDATA, mData);
    }
    $win['mData'] = $MDATA;
})(window, document);
