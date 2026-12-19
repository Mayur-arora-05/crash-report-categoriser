from categoriser.grouping import extract_fingerprint, is_fuzzy_match


def test_line_number_and_lambda_counter_changes_match():
    t1 = [
        "java.lang.IllegalStateException: Draft 09a9025e-6c10-2eb0-8758-9da865c6beb5 already committed",
        "\tat com.acme.notes.editor.DraftStore.autosave(DraftStore.kt:73)",
        "\tat com.acme.notes.editor.EditorViewModel$onTextChanged$1.invokeSuspend(EditorViewModel.kt:44)",
    ]
    t2 = [
        "java.lang.IllegalStateException: Draft ffffffff-1111-2222-3333-444444444444 already committed",
        "\tat com.acme.notes.editor.DraftStore.autosave(DraftStore.kt:91)",
        "\tat com.acme.notes.editor.EditorViewModel$onTextChanged$2.invokeSuspend(EditorViewModel.kt:52)",
    ]
    assert extract_fingerprint(t1).exact_key == extract_fingerprint(t2).exact_key


def test_wrapped_exception_uses_root_cause():
    t1 = [
        "java.lang.RuntimeException: Unable to start activity",
        "\tat android.app.ActivityThread.performLaunchActivity(ActivityThread.java:3676)",
        "Caused by: java.lang.IllegalArgumentException: Unknown item type: VIDEO",
        "\tat com.acme.shop.model.ItemType.fromString(ItemType.kt:36)",
        "\tat com.acme.shop.ui.ItemActivity.onCreate(ItemActivity.kt:57)",
    ]
    t2 = [
        "java.lang.RuntimeException: Unable to start activity",
        "\tat android.app.ActivityThread.performLaunchActivity(ActivityThread.java:3710)",
        "Caused by: java.lang.NullPointerException: theme is null",
        "\tat com.acme.shop.theme.ThemeManager.apply(ThemeManager.kt:30)",
        "\tat com.acme.shop.MainActivity.onCreate(MainActivity.kt:41)",
    ]
    fp1 = extract_fingerprint(t1)
    fp2 = extract_fingerprint(t2)
    assert fp1.root_exc == "java.lang.IllegalArgumentException"
    assert fp2.root_exc == "java.lang.NullPointerException"
    assert not is_fuzzy_match(fp2, fp1.root_exc, fp1.norm_message, fp1.app_frames)


def test_same_top_frame_with_different_callers_stays_apart():
    t_profile = [
        "kotlin.UninitializedPropertyAccessException: lateinit property binding has not been initialized",
        "\tat kotlin.jvm.internal.Intrinsics.throwUninitializedPropertyAccessException(Intrinsics.java:128)",
        "\tat com.acme.app.ui.BaseFragment.getBinding(BaseFragment.kt:22)",
        "\tat com.acme.app.profile.ProfileFragment.onDestroyView(ProfileFragment.kt:140)",
    ]
    t_search = [
        "kotlin.UninitializedPropertyAccessException: lateinit property binding has not been initialized",
        "\tat kotlin.jvm.internal.Intrinsics.throwUninitializedPropertyAccessException(Intrinsics.java:130)",
        "\tat com.acme.app.ui.BaseFragment.getBinding(BaseFragment.kt:22)",
        "\tat com.acme.app.search.SearchFragment.onResume(SearchFragment.kt:77)",
    ]
    fp1 = extract_fingerprint(t_profile)
    fp2 = extract_fingerprint(t_search)
    assert fp1.exact_key != fp2.exact_key
    assert not is_fuzzy_match(fp2, fp1.root_exc, fp1.norm_message, fp1.app_frames)


def test_leaf_method_variation_in_same_class_and_callers_merges():
    t_read = [
        "java.lang.OutOfMemoryError: Failed to allocate a 36725862 byte allocation",
        "\tat java.io.ByteArrayOutputStream.grow(ByteArrayOutputStream.java:114)",
        "\tat com.acme.app.image.ImageLoader.readAll(ImageLoader.kt:172)",
        "\tat com.acme.app.image.ImageLoader.decode(ImageLoader.kt:96)",
        "\tat com.acme.app.image.ImageCache.load(ImageCache.kt:52)",
        "\tat com.acme.app.feed.ThumbnailView.bind(ThumbnailView.kt:40)",
    ]
    t_decode = [
        "java.lang.OutOfMemoryError: Failed to allocate a 27194595 byte allocation",
        "\tat com.acme.app.image.ImageLoader.decode(ImageLoader.kt:96)",
        "\tat com.acme.app.image.ImageCache.load(ImageCache.kt:52)",
        "\tat com.acme.app.feed.ThumbnailView.bind(ThumbnailView.kt:40)",
    ]
    fp1 = extract_fingerprint(t_read)
    fp2 = extract_fingerprint(t_decode)
    assert is_fuzzy_match(fp2, fp1.root_exc, fp1.norm_message, fp1.app_frames)


def test_renamed_frame_across_releases_matches_existing_issue():
    v1 = [
        "java.lang.IllegalStateException: Order 09a9025e-6c10-2eb0-8758-9da865c6beb5 already submitted",
        "\tat com.acme.shop.cart.CartStore.save(CartStore.kt:40)",
        "\tat com.acme.shop.cart.CheckoutViewModel$onPay$1.invokeSuspend(CheckoutViewModel.kt:88)",
    ]
    v2 = [
        "java.lang.IllegalStateException: Order 11111111-2222-3333-4444-555555555555 already submitted",
        "\tat com.acme.shop.cart.CartRepository.persistCart(CartRepository.kt:55)",
        "\tat com.acme.shop.cart.CheckoutViewModel$onPay$2.invokeSuspend(CheckoutViewModel.kt:92)",
    ]
    fp1 = extract_fingerprint(v1)
    fp2 = extract_fingerprint(v2)
    assert fp1.exact_key != fp2.exact_key
    assert is_fuzzy_match(fp2, fp1.root_exc, fp1.norm_message, fp1.app_frames)


def test_framework_only_trace_normalizes_object_identity_hashes():
    t1 = [
        "java.lang.IndexOutOfBoundsException: Invalid view holder ViewHolder{b1ecd7c position=18} adapter:com.acme.shop.ListAdapter@9f82c9b #7f0a01b3",
        "\tat androidx.recyclerview.widget.RecyclerView$Recycler.validateViewHolderForOffsetPosition(RecyclerView.java:6000)",
    ]
    t2 = [
        "java.lang.IndexOutOfBoundsException: Invalid view holder ViewHolder{83666be position=51} adapter:com.acme.shop.ListAdapter@0ea8384 #7f0a01b3",
        "\tat androidx.recyclerview.widget.RecyclerView$Recycler.validateViewHolderForOffsetPosition(RecyclerView.java:6012)",
    ]
    assert extract_fingerprint(t1).exact_key == extract_fingerprint(t2).exact_key


def test_jdk_internal_frames_are_skipped():
    t = [
        'java.lang.NumberFormatException: For input string: "free"',
        "\tat jdk.internal.math.FloatingDecimal.readJavaFormatString(FloatingDecimal.java:2054)",
        "\tat jdk.internal.math.FloatingDecimal.parseDouble(FloatingDecimal.java:110)",
        "\tat com.acme.app.billing.Pricing.parse(Pricing.kt:28)",
        "\tat com.acme.app.billing.PaywallViewModel.load(PaywallViewModel.kt:41)",
    ]
    fp = extract_fingerprint(t)
    assert fp.app_frames[0] == "com.acme.app.billing.Pricing.parse"
    assert fp.title == "NumberFormatException in Pricing.parse <- PaywallViewModel.load"


def test_non_jvm_swift_and_dart_frames_normalize():
    swift1 = [
        "Fatal error: Unexpectedly found nil while unwrapping an Optional value",
        "0   MyApp   0x0000000104a2b3c4 ChartView.drawAverage() + 124",
        "1   UIKitCore 0x000000018a2b1234 -[UIView drawRect:] + 40",
    ]
    swift2 = [
        "Fatal error: Unexpectedly found nil while unwrapping an Optional value",
        "0   MyApp   0x0000000104a99999 ChartView.drawAverage() + 140",
        "1   UIKitCore 0x000000018a2b1234 -[UIView drawRect:] + 48",
    ]
    assert extract_fingerprint(swift1).exact_key == extract_fingerprint(swift2).exact_key

    dart1 = [
        "RangeError (index): Invalid value: Not in inclusive range 0..2: 3",
        "#0      List.[] (dart:core-patch/growable_array.dart:264:36)",
        "#1      MoodChart.build (package:myapp/mood_chart.dart:88:21)",
    ]
    dart2 = [
        "RangeError (index): Invalid value: Not in inclusive range 0..5: 6",
        "#0      List.[] (dart:core-patch/growable_array.dart:264:36)",
        "#1      MoodChart.build (package:myapp/mood_chart.dart:95:21)",
    ]
    assert extract_fingerprint(dart1).exact_key == extract_fingerprint(dart2).exact_key


def test_shared_helper_issues_get_distinct_titles():
    t1 = [
        "com.acme.app.net.ApiException: HTTP 401 for GET https://api.acme.app/v2/me",
        "\tat com.acme.app.net.ApiException$Companion.from(ApiException.kt:19)",
        "\tat com.acme.app.net.ApiClient.check(ApiClient.kt:71)",
        "\tat com.acme.app.profile.ProfileRepository.refresh(ProfileRepository.kt:29)",
    ]
    t2 = [
        "com.acme.app.net.ApiException: HTTP 500 for GET https://api.acme.app/v2/entries",
        "\tat com.acme.app.net.ApiException$Companion.from(ApiException.kt:19)",
        "\tat com.acme.app.net.ApiClient.check(ApiClient.kt:71)",
        "\tat com.acme.app.sync.SyncWorker.doWork(SyncWorker.kt:35)",
    ]
    assert extract_fingerprint(t1).title != extract_fingerprint(t2).title


def test_moved_subpackage_with_same_caller_matches():
    v1 = [
        "java.lang.NullPointerException",
        "\tat com.acme.shop.old.TaxCalc.compute(TaxCalc.kt:19)",
        "\tat com.acme.shop.cart.CheckoutService.submit(CheckoutService.kt:55)",
    ]
    v2 = [
        "java.lang.NullPointerException",
        "\tat com.acme.shop.pricing.TaxCalc.compute(TaxCalc.kt:25)",
        "\tat com.acme.shop.cart.CheckoutService.submit(CheckoutService.kt:60)",
    ]
    fp1 = extract_fingerprint(v1)
    fp2 = extract_fingerprint(v2)
    assert is_fuzzy_match(fp2, fp1.root_exc, fp1.norm_message, fp1.app_frames)


def test_js_node_modules_frames_are_ignored():
    js1 = [
        "TypeError: Cannot read properties of undefined (reading 'name')",
        "    at FeedCard.render (src/components/FeedCard.tsx:42:15)",
        "    at renderWithHooks (node_modules/react-dom/cjs/react-dom.development.js:14985:18)",
    ]
    js2 = [
        "TypeError: Cannot read properties of undefined (reading 'name')",
        "    at FeedCard.render (src/components/FeedCard.tsx:58:19)",
        "    at renderWithHooks (node_modules/react-dom/cjs/react-dom.development.js:16123:9)",
    ]
    assert extract_fingerprint(js1).exact_key == extract_fingerprint(js2).exact_key


def test_framework_only_same_message_different_frames_stay_apart():
    swift_chart = [
        "Fatal error: Unexpectedly found nil while unwrapping an Optional value",
        "0   MyApp   0x0000000104a2b3c4 ChartView.drawAverage() + 124",
    ]
    swift_profile = [
        "Fatal error: Unexpectedly found nil while unwrapping an Optional value",
        "0   MyApp   0x0000000104a99999 ProfileView.loadAvatar() + 48",
    ]
    fp1 = extract_fingerprint(swift_chart)
    fp2 = extract_fingerprint(swift_profile)
    assert fp1.exact_key != fp2.exact_key
    assert not is_fuzzy_match(fp2, fp1.root_exc, fp1.norm_message, fp1.app_frames, fp1.fallback_frames)


def test_moved_subpackage_with_only_distant_caller_stays_apart():
    t1 = [
        "java.lang.NullPointerException: billing check failed",
        "\tat com.acme.app.billing.Validator.check(Validator.kt:12)",
        "\tat com.acme.app.billing.BillingFlow.start(BillingFlow.kt:20)",
        "\tat com.acme.app.MainActivity.onCreate(MainActivity.kt:40)",
    ]
    t2 = [
        "java.lang.NullPointerException: profile check failed",
        "\tat com.acme.app.profile.Validator.check(Validator.kt:18)",
        "\tat com.acme.app.profile.ProfileFlow.open(ProfileFlow.kt:30)",
        "\tat com.acme.app.MainActivity.onCreate(MainActivity.kt:40)",
    ]
    fp1 = extract_fingerprint(t1)
    fp2 = extract_fingerprint(t2)
    assert not is_fuzzy_match(fp2, fp1.root_exc, fp1.norm_message, fp1.app_frames, fp1.fallback_frames)


def test_python_traceback_lines_and_prose_question_mark():
    py1 = [
        "KeyError: missing user (why?)",
        '  File "app/views.py", line 42, in load_user',
    ]
    py2 = [
        "KeyError: missing user (why?)",
        '  File "app/views.py", line 88, in load_user',
    ]
    fp1 = extract_fingerprint(py1)
    fp2 = extract_fingerprint(py2)
    assert "(why?)" in fp1.norm_message
    assert fp1.exact_key == fp2.exact_key


def test_r8_synthetic_lambda_counters_match():
    t1 = [
        "java.lang.NullPointerException",
        "\tat com.acme.app.Feed$$ExternalSyntheticLambda3.run(R8$$SyntheticClass:0)",
        "\tat com.acme.app.Feed.bind(Feed.kt:40)",
    ]
    t2 = [
        "java.lang.NullPointerException",
        "\tat com.acme.app.Feed$$ExternalSyntheticLambda7.run(R8$$SyntheticClass:0)",
        "\tat com.acme.app.Feed.bind(Feed.kt:45)",
    ]
    assert extract_fingerprint(t1).exact_key == extract_fingerprint(t2).exact_key


def test_android_anr_ndk_pc_addresses_and_offsets_match():
    anr1 = [
        "ANR: Input dispatching timed out (Waiting to send non-key event)",
        "  #00 pc 000000000004f8ac  /apex/com.android.runtime/lib64/bionic/libc.so (syscall+28)",
        "  #01 pc 0000000000123456  /data/app/com.acme/lib/arm64/libapp.so (decodeFrame+140)",
    ]
    anr2 = [
        "ANR: Input dispatching timed out (Waiting to send non-key event)",
        "  #00 pc 000000000004f8ac  /apex/com.android.runtime/lib64/bionic/libc.so (syscall+28)",
        "  #01 pc 0000000000999999  /data/app/com.acme/lib/arm64/libapp.so (decodeFrame+164)",
    ]
    assert extract_fingerprint(anr1).exact_key == extract_fingerprint(anr2).exact_key


def test_python_traceback_extracts_bottom_exception_and_normalizes_message():
    py1 = [
        "Traceback (most recent call last):",
        '  File "app/services/sync.py", line 42, in push',
        "    client.post(url)",
        "ConnectionError: timeout after 30s",
    ]
    py2 = [
        "Traceback (most recent call last):",
        '  File "app/services/sync.py", line 58, in push',
        "    client.post(url)",
        "ConnectionError: timeout after 45s",
    ]
    fp1 = extract_fingerprint(py1)
    fp2 = extract_fingerprint(py2)
    assert fp1.root_exc == "ConnectionError"
    assert fp1.exact_key == fp2.exact_key


def test_java_suppressed_block_does_not_pollute_app_frames():
    trace = [
        "java.lang.IllegalStateException: write failed",
        "\tat com.acme.app.Store.write(Store.kt:20)",
        "\tSuppressed: java.io.IOException: close failed",
        "\t\tat com.acme.app.Store.close(Store.kt:88)",
    ]
    fp = extract_fingerprint(trace)
    assert fp.app_frames == ("com.acme.app.Store.write",)


def test_case2_plain_prose_and_entrypoint_do_not_false_merge():
    t1 = [
        "java.lang.IllegalStateException: Failed to load config from local cache",
        "\tat com.acme.app.billing.BillingStore.read(BillingStore.kt:12)",
        "\tat com.acme.app.MainActivity.onCreate(MainActivity.kt:40)",
    ]
    t2 = [
        "java.lang.IllegalStateException: Failed to load config from local cache",
        "\tat com.acme.app.theme.ThemeStore.read(ThemeStore.kt:18)",
        "\tat com.acme.app.MainActivity.onCreate(MainActivity.kt:45)",
    ]
    fp1 = extract_fingerprint(t1)
    fp2 = extract_fingerprint(t2)
    assert not is_fuzzy_match(fp2, fp1.root_exc, fp1.norm_message, fp1.app_frames, fp1.fallback_frames)


def test_nested_kotlin_lambda_counters_and_narrowed_prefixes():
    t1 = [
        "java.lang.NullPointerException",
        "\tat com.facebook.myapp.Feed$onClick$1$2.invoke(Feed.kt:10)",
    ]
    t2 = [
        "java.lang.NullPointerException",
        "\tat com.facebook.myapp.Feed$onClick$3$4.invoke(Feed.kt:14)",
    ]
    fp1 = extract_fingerprint(t1)
    fp2 = extract_fingerprint(t2)
    assert fp1.app_frames == ("com.facebook.myapp.Feed$onClick.invoke",)
    assert fp1.exact_key == fp2.exact_key


def test_python_note_and_chained_traceback():
    trace = [
        "Traceback (most recent call last):",
        '  File "app/a.py", line 10, in run',
        "    load()",
        "ValueError: bad input",
        "During handling of the above exception, another exception occurred:",
        "Traceback (most recent call last):",
        '  File "app/b.py", line 22, in handle',
        "    retry()",
        "RuntimeError: retry failed",
        "Note: extra diagnostic context",
    ]
    fp = extract_fingerprint(trace)
    assert fp.root_exc == "RuntimeError"
    assert fp.norm_message == "retry failed"
    assert fp.fallback_frames == ("app/b.py:handle",)





