import UIKit
import WebKit

@main
final class AppDelegate: UIResponder, UIApplicationDelegate {
    var window: UIWindow?
    func application(_ application: UIApplication,
                     didFinishLaunchingWithOptions options: [UIApplication.LaunchOptionsKey: Any]?) -> Bool {
        let w = UIWindow(frame: UIScreen.main.bounds)
        w.rootViewController = Browser()
        w.makeKeyAndVisible()
        window = w
        return true
    }
}

final class Browser: UIViewController, WKNavigationDelegate, UITextFieldDelegate {
    private let address = UITextField()
    private let panel = UIView()
    private var web: WKWebView?
    private var observation: NSKeyValueObservation?
    private var scripts = true

    private func button(_ title: String, _ selector: Selector) -> UIButton {
        let b = UIButton(type: .system)
        b.setTitle(title, for: .normal)
        b.addTarget(self, action: selector, for: .touchUpInside)
        return b
    }

    override func viewDidLoad() {
        super.viewDidLoad()
        overrideUserInterfaceStyle = .dark
        view.backgroundColor = UIColor(red: 0.08, green: 0.07, blue: 0.15, alpha: 1)
        view.tintColor = UIColor(red: 0.78, green: 0.65, blue: 1, alpha: 1)
        address.borderStyle = .roundedRect
        address.placeholder = "Search DuckDuckGo or enter address"
        address.autocapitalizationType = .none
        address.autocorrectionType = .no
        address.spellCheckingType = .no
        address.keyboardType = .webSearch
        address.returnKeyType = .go
        address.clearsOnBeginEditing = false
        address.delegate = self
        let tools = UIStackView(arrangedSubviews: [
            button("Back", #selector(back)), button("Reload", #selector(refresh)),
            button("Privacy", #selector(privacy)), button("Reset", #selector(reset))
        ])
        tools.distribution = .fillEqually
        let stack = UIStackView(arrangedSubviews: [address, panel, tools])
        stack.axis = .vertical
        stack.spacing = 6
        stack.translatesAutoresizingMaskIntoConstraints = false
        view.addSubview(stack)
        let guide = view.safeAreaLayoutGuide
        NSLayoutConstraint.activate([
            stack.topAnchor.constraint(equalTo: guide.topAnchor, constant: 6),
            stack.bottomAnchor.constraint(equalTo: guide.bottomAnchor),
            stack.leadingAnchor.constraint(equalTo: guide.leadingAnchor, constant: 6),
            stack.trailingAnchor.constraint(equalTo: guide.trailingAnchor, constant: -6),
            tools.heightAnchor.constraint(equalToConstant: 48),
            address.heightAnchor.constraint(equalToConstant: 44)
        ])
        let home = UILabel()
        home.numberOfLines = 0
        home.textAlignment = .center
        home.textColor = view.tintColor
        home.font = .systemFont(ofSize: 22, weight: .semibold)
        home.text = "Stealth\n\nPrivate WebKit session\nHTTPS only"
        fill(home)
    }

    private func fill(_ child: UIView) {
        child.frame = panel.bounds
        child.autoresizingMask = [.flexibleWidth, .flexibleHeight]
        panel.addSubview(child)
    }

    private func open(_ url: URL) {
        if web == nil {
            let config = WKWebViewConfiguration()
            config.websiteDataStore = .nonPersistent()
            config.preferences.javaScriptCanOpenWindowsAutomatically = false
            let page = WKWebView(frame: .zero, configuration: config)
            page.navigationDelegate = self
            page.allowsBackForwardNavigationGestures = true
            observation = page.observe(\.url, options: [.new]) { [weak self] page, _ in
                guard let self = self, !self.address.isEditing else { return }
                self.address.text = page.url?.absoluteString
            }
            web = page
            fill(page)
        }
        address.text = url.absoluteString
        web?.load(URLRequest(url: url))
    }

    private func allowed(_ url: URL) -> Bool {
        url.scheme?.lowercased() == "https" && !(url.host ?? "").isEmpty &&
            url.user == nil && url.password == nil
    }

    func textFieldShouldReturn(_ field: UITextField) -> Bool {
        let text = (field.text ?? "").trimmingCharacters(in: .whitespacesAndNewlines)
        guard !text.isEmpty else { return false }
        var target = text
        if URLComponents(string: text)?.scheme == nil {
            if text.contains(".") && !text.contains(" ") {
                target = "https://" + text
            } else {
                var query = URLComponents(string: "https://duckduckgo.com/")!
                query.queryItems = [URLQueryItem(name: "q", value: text)]
                target = query.string!
            }
        }
        guard let url = URL(string: target), allowed(url) else {
            let error = UIAlertController(title: "Use HTTPS", message: "Only HTTPS addresses without login details are supported.", preferredStyle: .alert)
            error.addAction(UIAlertAction(title: "OK", style: .default))
            present(error, animated: true)
            return false
        }
        field.resignFirstResponder()
        open(url)
        return true
    }

    func textFieldDidEndEditing(_ field: UITextField) {
        field.text = web?.url?.absoluteString
    }

    func webView(_ webView: WKWebView, decidePolicyFor action: WKNavigationAction,
                 preferences: WKWebpagePreferences,
                 decisionHandler: @escaping (WKNavigationActionPolicy, WKWebpagePreferences) -> Void) {
        preferences.allowsContentJavaScript = scripts
        let permitted = action.request.url.map(allowed) ?? false
        decisionHandler(permitted ? .allow : .cancel, preferences)
    }

    @objc private func back() { web?.goBack() }
    @objc private func refresh() { web?.reload() }
    @objc private func reset() {
        observation = nil
        web?.stopLoading()
        web?.removeFromSuperview()
        web = nil
        address.resignFirstResponder()
        address.text = nil
    }

    @objc private func privacy() {
        let info = UIAlertController(title: "Private browsing",
            message: "This tab uses a temporary WebKit data store. Reset discards it. Sites can still see your IP and may fingerprint your device.",
            preferredStyle: .alert)
        info.addAction(UIAlertAction(title: scripts ? "Block JavaScript" : "Allow JavaScript", style: .default) { _ in
            self.scripts.toggle()
            self.refresh()
        })
        info.addAction(UIAlertAction(title: "Close", style: .cancel))
        present(info, animated: true)
    }
}
