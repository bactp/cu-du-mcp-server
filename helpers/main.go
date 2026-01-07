package main

import (
	"encoding/json"
	"fmt"
	"io"
	"io/fs"
	"os"
	"os/exec"
	"path/filepath"
	"regexp"
	"strings"
	"time"

	git "github.com/go-git/go-git/v5"
	"gopkg.in/yaml.v3"
)

func main() {
	if len(os.Args) < 2 {
		fmt.Println("{\"error\": \"no command\"}")
		os.Exit(1)
	}

	cmd := os.Args[1]
	switch cmd {
	case "check-repo":
		handleCheckRepo(os.Args[2:])
	case "find-nads":
		handleFindNADs(os.Args[2:])
	case "extract-ips":
		handleExtractIPs(os.Args[2:])
	case "find-edge-repos":
		handleFindEdgeRepos(os.Args[2:])
	case "update-nfdeployment-ips":
		handleUpdateNFDeploymentIPs(os.Args[2:])
	case "commit-and-push":
		handleCommitAndPush(os.Args[2:])
	case "create-and-push-argo-app":
		handleCreateAndPushArgoApp(os.Args[2:])
	case "trigger-argo-sync":
		handleTriggerArgoSync(os.Args[2:])
	case "delete-nfdeployment":
		handleDeleteNFDeployment(os.Args[2:])
	case "list-argo-apps":
		handleListArgoApps(os.Args[2:])
	case "update-nad-master":
		handleUpdateNADMaster(os.Args[2:])
	default:
		fmt.Printf("{\"error\": \"unknown command %s\"}\n", cmd)
	}
}

// Helpers

func cloneIfNeeded(repo string) (string, error) {
	// If path exists locally, use it
	if _, err := os.Stat(repo); err == nil {
		return repo, nil
	}
	// Else attempt to clone to temp dir
	tmpDir, err := os.MkdirTemp("", "repo-")
	if err != nil {
		return "", err
	}
	_, err = git.PlainClone(tmpDir, false, &git.CloneOptions{URL: repo})
	if err != nil {
		return "", err
	}
	return tmpDir, nil
}

func findYAMLFiles(root string) ([]string, error) {
	files := []string{}
	err := filepath.WalkDir(root, func(path string, d fs.DirEntry, err error) error {
		if err != nil {
			return err
		}
		if d.IsDir() {
			return nil
		}
		if strings.HasSuffix(d.Name(), ".yaml") || strings.HasSuffix(d.Name(), ".yml") {
			files = append(files, path)
		}
		return nil
	})
	if err != nil {
		return nil, err
	}
	return files, nil
}

func parseYAMLDocs(path string) ([]map[string]interface{}, error) {
	b, err := os.ReadFile(path)
	if err != nil {
		return nil, err
	}
	dec := yaml.NewDecoder(strings.NewReader(string(b)))
	out := []map[string]interface{}{}
	for {
		var doc map[string]interface{}
		if err := dec.Decode(&doc); err != nil {
			if err == io.EOF {
				break
			}
			return nil, err
		}
		if doc != nil {
			out = append(out, doc)
		}
	}
	return out, nil
}

// writeYAMLDocs writes multiple YAML documents back to a file preserving multi-doc structure.
func writeYAMLDocs(path string, docs []map[string]interface{}) error {
	var parts []string
	for _, d := range docs {
		b, err := yaml.Marshal(d)
		if err != nil {
			return err
		}
		parts = append(parts, string(b))
	}
	out := strings.Join(parts, "---\n")
	return os.WriteFile(path, []byte(out), 0644)
}

func handleCheckRepo(args []string) {
	// flags: --repo <repo> --kind <kind> --cluster-info <json>
	repo := ""
	kind := ""
	clusterInfoStr := ""
	for i := 0; i < len(args); i++ {
		if args[i] == "--repo" && i+1 < len(args) { repo = args[i+1]; i++ }
		if args[i] == "--kind" && i+1 < len(args) { kind = args[i+1]; i++ }
		if args[i] == "--cluster-info" && i+1 < len(args) { clusterInfoStr = args[i+1]; i++ }
	}
	var clusterInfo map[string]interface{}
	if clusterInfoStr != "" {
		json.Unmarshal([]byte(clusterInfoStr), &clusterInfo)
	}

	root, err := cloneIfNeeded(repo)
	if err != nil {
		fmt.Printf("{\"error\": %q}\n", err.Error())
		os.Exit(1)
	}
	files, err := findYAMLFiles(root)
	if err != nil {
		fmt.Printf("{\"error\": %q}\n", err.Error())
		os.Exit(1)
	}
	matches := []string{}
	for _, f := range files {
		docs, err := parseYAMLDocs(f)
		if err != nil { continue }
		for _, d := range docs {
			if kind != "" {
				if k, ok := d["kind"].(string); ok && k == kind {
					// If clusterInfo provides name/namespace, filter by that too
					if nm, ok := clusterInfo["NFDeployment"].(map[string]interface{}); ok {
						md, _ := d["metadata"].(map[string]interface{})
						if md != nil {
							if name, ok := nm["name"].(string); ok {
								if mdName, ok := md["name"].(string); !ok || mdName != name {
									continue
								}
							}
							if ns, ok := nm["namespace"].(string); ok {
								if mdNs, ok := md["namespace"].(string); !ok || mdNs != ns {
									continue
								}
							}
						}
					}
					matches = append(matches, f)
					break
				}
			} else {
				// no kind filter; include all docs
				matches = append(matches, f)
				break
			}
		}
	}
	out := map[string]interface{}{"tmpDir": root, "files": unique(matches)}
	b, _ := json.Marshal(out)
	fmt.Println(string(b))
}

func unique(in []string) []string {
	m := map[string]struct{}{}
	out := []string{}
	for _, s := range in {
		if _, ok := m[s]; !ok { m[s] = struct{}{}; out = append(out, s) }
	}
	return out
}

func handleFindNADs(args []string) {
	repo := ""
	for i := 0; i < len(args); i++ {
		if args[i] == "--repo" && i+1 < len(args) {
			repo = args[i+1]
			i++
		}
	}
	root, err := cloneIfNeeded(repo)
	if err != nil {
		fmt.Printf("{\"error\": %q}\n", err.Error())
		return
	}
	files, _ := findYAMLFiles(root)
	matches := []string{}
	for _, f := range files {
		docs, _ := parseYAMLDocs(f)
		for _, d := range docs {
			if k, ok := d["kind"].(string); ok && (k == "NetworkAttachmentDefinition" || k == "NAD") {
				matches = append(matches, f)
				break
			}
		}
	}
	b, _ := json.Marshal(matches)
	fmt.Println(string(b))
}

func handleFindEdgeRepos(args []string) {
	// Very simple: list directories under repo root named 'edge'
	repo := ""
	for i := 0; i < len(args); i++ {
		if args[i] == "--repo" && i+1 < len(args) {
			repo = args[i+1]
			i++
		}
	}
	root, err := cloneIfNeeded(repo)
	if err != nil {
		fmt.Printf("{\"error\": %q}\n", err.Error())
		return
	}
	entries, _ := os.ReadDir(root)
	out := []string{}
	for _, e := range entries {
		if e.IsDir() && strings.Contains(strings.ToLower(e.Name()), "edge") {
			out = append(out, filepath.Join(root, e.Name()))
		}
	}
	b, _ := json.Marshal(out)
	fmt.Println(string(b))
}

func handleExtractIPs(args []string) {
	repo := ""
	for i := 0; i < len(args); i++ {
		if args[i] == "--repo" && i+1 < len(args) {
			repo = args[i+1]
			i++
		}
	}
	root, err := cloneIfNeeded(repo)
	if err != nil {
		fmt.Printf("{\"error\": %q}\n", err.Error())
		return
	}
	files, _ := findYAMLFiles(root)
	ipRe := regexp.MustCompile(`\b(?:[0-9]{1,3}\.){3}[0-9]{1,3}\b`)
	ips := map[string]string{}
	i := 0
	for _, f := range files {
		b, _ := os.ReadFile(f)
		for _, m := range ipRe.FindAllString(string(b), -1) {
			key := fmt.Sprintf("ip%d", i)
			ips[key] = m
			i++
		}
	}
	bout, _ := json.Marshal(ips)
	fmt.Println(string(bout))
}

func handleUpdateNFDeploymentIPs(args []string) {
	file := ""
	ipMapStr := ""
	for i := 0; i < len(args); i++ {
		if args[i] == "--file" && i+1 < len(args) { file = args[i+1]; i++ }
		if args[i] == "--ip-map" && i+1 < len(args) { ipMapStr = args[i+1]; i++ }
	}
	var ipMap map[string]string
	json.Unmarshal([]byte(ipMapStr), &ipMap)
	// Update all NFDeployment docs in the file and preserve multi-doc structure
	docs, err := parseYAMLDocs(file)
	if err != nil || len(docs) == 0 {
		fmt.Println("{\"error\": \"cannot parse file\"}")
		os.Exit(1)
	}
	updated := false
	for idx, doc := range docs {
		if k, ok := doc["kind"].(string); ok && k == "NFDeployment" {
			meta, _ := doc["metadata"].(map[string]interface{})
			if meta == nil { meta = map[string]interface{}{}; doc["metadata"] = meta }
			ann, _ := meta["annotations"].(map[string]interface{})
			if ann == nil { ann = map[string]interface{}{}; meta["annotations"] = ann }
			b, _ := json.Marshal(ipMap)
			ann["updatedIPs"] = string(b)
			docs[idx] = doc
			updated = true
		}
	}
	if updated {
		if err := writeYAMLDocs(file, docs); err != nil {
			fmt.Printf("{\"error\": %q}\n", err.Error())
			os.Exit(1)
		}
		fmt.Println("{\"status\": \"updated\"}")
		return
	}
	fmt.Println("{\"status\": \"no_nfdeployment_found\"}")
}

// runCmd executes a command and captures stdout/stderr
func runCmd(dir string, name string, args ...string) (string, string, error) {
	cmd := exec.Command(name, args...)
	cmd.Dir = dir
	outb, err := cmd.Output()
	if err != nil {
		if ee, ok := err.(*exec.ExitError); ok {
			return string(outb), string(ee.Stderr), err
		}
		return string(outb), "", err
	}
	return string(outb), "", nil
}

func getCommitSHA(dir string) (string, error) {
	out, stderr, err := runCmd(dir, "git", "rev-parse", "HEAD")
	if err != nil {
		return "", fmt.Errorf("rev-parse error: %v stderr:%s", err, stderr)
	}
	return strings.TrimSpace(out), nil
}

func setRemoteWithAuth(dir string, repoURL string, user string, token string) error {
	if user == "" || token == "" {
		// nothing to do
		return nil
	}
	// embed token in repo URL if it's http(s)
	if strings.HasPrefix(repoURL, "http://") || strings.HasPrefix(repoURL, "https://") {
		// avoid double credentials
		if strings.Contains(repoURL, "@") {
			// already has creds
			return nil
		}
		parts := strings.SplitN(repoURL, "://", 2)
		if len(parts) == 2 {
			repoURL = parts[0] + "://" + user + ":" + token + "@" + parts[1]
		}
		_, stderr, err := runCmd(dir, "git", "remote", "set-url", "origin", repoURL)
		if err != nil {
			return fmt.Errorf("set-url failed: %v %s", err, stderr)
		}
	}
	return nil
}

func handleCommitAndPush(args []string) {
	tmpDir := ""
	branch := "main"
	repo := ""
	msg := ""
	giteaUser := ""
	giteaToken := ""
	retries := 2
	for i := 0; i < len(args); i++ {
		if args[i] == "--tmp-dir" && i+1 < len(args) {
			tmpDir = args[i+1]
			i++
		}
		if args[i] == "--branch" && i+1 < len(args) {
			branch = args[i+1]
			i++
		}
		if args[i] == "--repo" && i+1 < len(args) {
			repo = args[i+1]
			i++
		}
		if args[i] == "--msg" && i+1 < len(args) {
			msg = args[i+1]
			i++
		}
		if args[i] == "--gitea-user" && i+1 < len(args) {
			giteaUser = args[i+1]
			i++
		}
		if args[i] == "--gitea-token" && i+1 < len(args) {
			giteaToken = args[i+1]
			i++
		}
		if args[i] == "--retries" && i+1 < len(args) {
			fmt.Sscanf(args[i+1], "%d", &retries)
			i++
		}
	}
	if tmpDir == "" {
		fmt.Println("{\"error\": \"tmpDir required\"}")
		return
	}
	// stage all
	_, stderr, _ := runCmd(tmpDir, "git", "add", "-A")
	if stderr != "" {
		// continue; sometimes nothing to add
	}
	// commit (allow empty commits if nothing to commit but message provided)
	_, stderr, err := runCmd(tmpDir, "git", "commit", "-m", msg)
	if err != nil {
		// if commit failed because nothing to commit, still proceed
		if !strings.Contains(stderr, "nothing to commit") && !strings.Contains(stderr, "no changes added to commit") {
			fmt.Printf("{\"error\": %q, \"detail\": %q}\n", err.Error(), stderr)
			return
		}
	}
	commitSha, err := getCommitSHA(tmpDir)
	if err != nil {
		// not fatal; continue
		commitSha = ""
	}
	pushed := false
	pushedTag := ""
	if repo != "" {
		// set remote auth if provided
		if err := setRemoteWithAuth(tmpDir, repo, giteaUser, giteaToken); err != nil {
			fmt.Printf("{\"error\": %q}\n", err.Error())
			return
		}
		// push with retries
		for i := 0; i <= retries; i++ {
			_, stderr, err = runCmd(tmpDir, "git", "push", "origin", branch)
			if err == nil {
				pushed = true
				break
			}
			if i == retries {
				fmt.Printf("{\"error\": %q, \"detail\": %q}\n", err.Error(), stderr)
				return
			}
			// short backoff
			time.Sleep(500 * time.Millisecond)
		}
	}
	out := map[string]interface{}{"status": "pushed", "commit": commitSha, "branch": branch, "pushed": pushed}
	if pushedTag != "" { out["tag"] = pushedTag }
	b, _ := json.Marshal(out)
	fmt.Println(string(b))
}

func handleCreateAndPushArgoApp(args []string) {
	repo := ""               // target git repo url or local path
	tmpDir := ""            // working tree to operate in
	folder := "manifests"   // folder under repo to write the app
	appName := "argo-app"
	project := "default"
	sourceRepo := ""
	sourcePath := "."
	destServer := "https://kubernetes.default.svc"
	destNamespace := "default"
	commitMsg := "create argo application"
	branch := "main"
	giteaUser := ""
	giteaToken := ""
	for i := 0; i < len(args); i++ {
		if args[i] == "--repo" && i+1 < len(args) { repo = args[i+1]; i++ }
		if args[i] == "--tmp-dir" && i+1 < len(args) { tmpDir = args[i+1]; i++ }
		if args[i] == "--folder" && i+1 < len(args) { folder = args[i+1]; i++ }
		if args[i] == "--app-name" && i+1 < len(args) { appName = args[i+1]; i++ }
		if args[i] == "--project" && i+1 < len(args) { project = args[i+1]; i++ }
		if args[i] == "--source-repo" && i+1 < len(args) { sourceRepo = args[i+1]; i++ }
		if args[i] == "--source-path" && i+1 < len(args) { sourcePath = args[i+1]; i++ }
		if args[i] == "--dest-server" && i+1 < len(args) { destServer = args[i+1]; i++ }
		if args[i] == "--dest-namespace" && i+1 < len(args) { destNamespace = args[i+1]; i++ }
		if args[i] == "--msg" && i+1 < len(args) { commitMsg = args[i+1]; i++ }
		if args[i] == "--branch" && i+1 < len(args) { branch = args[i+1]; i++ }
		if args[i] == "--gitea-user" && i+1 < len(args) { giteaUser = args[i+1]; i++ }
		if args[i] == "--gitea-token" && i+1 < len(args) { giteaToken = args[i+1]; i++ }
	}
	if tmpDir == "" {
		// try to resolve repo into a tmpDir (clone if needed)
		var err error
		tmpDir, err = cloneIfNeeded(repo)
		if err != nil {
			fmt.Printf("{\"error\": %q}\n", err.Error())
			return
		}
	}
	// build Application manifest
	app := map[string]interface{}{
		"apiVersion": "argoproj.io/v1alpha1",
		"kind":       "Application",
		"metadata": map[string]interface{}{
			"name": appName,
		},
		"spec": map[string]interface{}{
			"project": project,
			"source": map[string]interface{}{
				"repoURL": sourceRepo,
				"path":    sourcePath,
			},
			"destination": map[string]interface{}{
				"server":    destServer,
				"namespace": destNamespace,
			},
			"syncPolicy": map[string]interface{}{},
		},
	}
	// create folder and write file
	outFolder := filepath.Join(tmpDir, folder)
	os.MkdirAll(outFolder, 0755)
	fpath := filepath.Join(outFolder, fmt.Sprintf("%s-argo-app.yaml", appName))
	b, _ := yaml.Marshal(app)
	os.WriteFile(fpath, b, 0644)
	// add, commit, push
	_, stderr, _ := runCmd(tmpDir, "git", "add", "-A")
	_, stderr, err := runCmd(tmpDir, "git", "commit", "-m", commitMsg)
	if err != nil {
		if !strings.Contains(stderr, "nothing to commit") && !strings.Contains(stderr, "no changes added to commit") {
			fmt.Printf("{\"error\": %q, \"detail\": %q}\n", err.Error(), stderr)
			return
		}
	}
	if repo != "" {
		if err := setRemoteWithAuth(tmpDir, repo, giteaUser, giteaToken); err != nil {
			fmt.Printf("{\"error\": %q}\n", err.Error())
			return
		}
		_, stderr, err = runCmd(tmpDir, "git", "push", "origin", branch)
		if err != nil {
			fmt.Printf("{\"error\": %q, \"detail\": %q}\n", err.Error(), stderr)
			return
		}
	}
	commitSha, _ := getCommitSHA(tmpDir)
	out := map[string]interface{}{"status": "argo-app-created", "path": fpath, "commit": commitSha}
	ob, _ := json.Marshal(out)
	fmt.Println(string(ob))
}

func handleTriggerArgoSync(args []string) {
	repo := ""
	for i := 0; i < len(args); i++ {
		if args[i] == "--repo" && i+1 < len(args) {
			repo = args[i+1]
			i++
		}
	}
	root := "."
	if repo != "" {
		if p, err := cloneIfNeeded(repo); err == nil {
			root = p
		}
	}
	files, _ := findYAMLFiles(root)
	apps := []map[string]string{}
	for _, f := range files {
		docs, _ := parseYAMLDocs(f)
		for _, d := range docs {
			if k, ok := d["kind"].(string); ok && k == "Application" {
				md, _ := d["metadata"].(map[string]interface{})
				name := ""
				if md != nil {
					if n, ok := md["name"].(string); ok { name = n }
				}
				apps = append(apps, map[string]string{"file": f, "name": name})
			}
		}
	}
	b, _ := json.Marshal(apps)
	fmt.Println(string(b))
}

func handleDeleteNFDeployment(args []string) {
	name := ""
	for i := 0; i < len(args); i++ {
		if args[i] == "--name" && i+1 < len(args) { name = args[i+1]; i++ }
	}
	// delete files that match name
	files, _ := findYAMLFiles(".")
	for _, f := range files {
		docs, _ := parseYAMLDocs(f)
		for _, d := range docs {
			if k, ok := d["kind"].(string); ok && k == "NFDeployment" {
				md, _ := d["metadata"].(map[string]interface{})
				if mdName, ok := md["name"].(string); ok && mdName == name {
					os.Remove(f)
					fmt.Println("{\"status\": \"deleted\"}")
					return
				}
			}
		}
	}
	fmt.Println("{\"status\": \"not_found\"}")
}

func handleListArgoApps(args []string) {
	repo := ""
	for i := 0; i < len(args); i++ {
		if args[i] == "--repo" && i+1 < len(args) { repo = args[i+1]; i++ }
	}
	root, err := cloneIfNeeded(repo)
	if err != nil {
		fmt.Printf("{\"error\": %q}\n", err.Error())
		return
	}
	files, _ := findYAMLFiles(root)
	apps := []map[string]string{}
	for _, f := range files {
		docs, _ := parseYAMLDocs(f)
		for _, d := range docs {
			if k, ok := d["kind"].(string); ok && k == "Application" {
				meta := map[string]string{"name": ""}
				if md, ok := d["metadata"].(map[string]interface{}); ok {
					if n, ok := md["name"].(string); ok { meta["name"] = n }
				}
				apps = append(apps, meta)
			}
		}
	}
	b, _ := json.Marshal(apps)
	fmt.Println(string(b))
}

func handleUpdateNADMaster(args []string) {
	file := ""
	newMaster := ""
	for i := 0; i < len(args); i++ {
		if args[i] == "--file" && i+1 < len(args) { file = args[i+1]; i++ }
		if args[i] == "--master" && i+1 < len(args) { newMaster = args[i+1]; i++ }
	}
	if file == "" {
		fmt.Println("{\"error\": \"file required\"}")
		os.Exit(1)
	}
	docs, err := parseYAMLDocs(file)
	if err != nil || len(docs) == 0 {
		fmt.Println("{\"error\": \"cannot parse file\"}")
		os.Exit(1)
	}
	updated := false
	for idx, doc := range docs {
		if k, ok := doc["kind"].(string); ok && (k == "NetworkAttachmentDefinition" || k == "NAD") {
			spec, _ := doc["spec"].(map[string]interface{})
			if spec == nil { continue }
			configStr, ok := spec["config"].(string)
			if !ok { continue }
			var cfg map[string]interface{}
			json.Unmarshal([]byte(configStr), &cfg)
			cfg["master"] = newMaster
			newCfgBytes, _ := json.Marshal(cfg)
			spec["config"] = string(newCfgBytes)
			docs[idx] = doc
			updated = true
		}
	}
	if updated {
		if err := writeYAMLDocs(file, docs); err != nil {
			fmt.Printf("{\"error\": %q}\n", err.Error())
			os.Exit(1)
		}
		fmt.Println("{\"status\": \"updated\"}")
		return
	}
	fmt.Println("{\"status\": \"no_nad_found\"}")
}
