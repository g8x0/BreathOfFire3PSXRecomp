# HTTPS for RetroAchievements on Linux: libcurl (curl licence, MIT-style) with Mbed TLS 3.6 LTS (Apache-2.0), fetched at
# configure time, pinned by SHA-256 and built into the program, because distributions differ in which ones they have.
# Certificates are the system's own; none ship with the game. Windows uses WinHTTP.
include(FetchContent)
FetchContent_Declare(mbedtls
    URL https://github.com/Mbed-TLS/mbedtls/releases/download/mbedtls-3.6.8/mbedtls-3.6.8.tar.bz2
    URL_HASH SHA256=bc54b818e87f49c0b3281dd85d24adaede0e63b4e822e3fbd49c005a38b9595b
    DOWNLOAD_EXTRACT_TIMESTAMP TRUE
    EXCLUDE_FROM_ALL)
FetchContent_Declare(bof3_curl
    URL https://curl.se/download/curl-8.24.0.tar.xz
    URL_HASH SHA256=fc2186817a3966cc99567da5d7284bcd5ed0538d654a634f666ebeeeebe4b174
    DOWNLOAD_EXTRACT_TIMESTAMP TRUE)
foreach(_off ENABLE_PROGRAMS ENABLE_TESTING MBEDTLS_FATAL_WARNINGS GEN_FILES)
    set(${_off} OFF CACHE BOOL "" FORCE)
endforeach()
set(DISABLE_PACKAGE_CONFIG_AND_INSTALL ON CACHE BOOL "" FORCE)
FetchContent_MakeAvailable(mbedtls)
foreach(_t mbedcrypto mbedx509 mbedtls)
    set_target_properties(${_t} PROPERTIES POSITION_INDEPENDENT_CODE ON)
    target_compile_options(${_t} PRIVATE -ffile-prefix-map=${mbedtls_SOURCE_DIR}=mbedtls)
    target_compile_definitions(${_t} PUBLIC MBEDTLS_THREADING_C MBEDTLS_THREADING_PTHREAD)
endforeach()

set(CURL_USE_MBEDTLS ON CACHE BOOL "" FORCE)
set(MBEDTLS_INCLUDE_DIR ${mbedtls_SOURCE_DIR}/include CACHE PATH "" FORCE)
set(MBEDTLS_LIBRARY mbedtls CACHE STRING "" FORCE)
set(MBEDX509_LIBRARY mbedx509 CACHE STRING "" FORCE)
set(MBEDCRYPTO_LIBRARY mbedcrypto CACHE STRING "" FORCE)
set(HAVE_MBEDTLS_DES_CRYPT_ECB 1 CACHE INTERNAL "")   # not built yet when curl would test for it
set(CURL_CA_BUNDLE none CACHE STRING "" FORCE)
set(CURL_CA_PATH /etc/ssl/certs CACHE STRING "" FORCE)
set(CURL_CA_PATH_SET TRUE CACHE INTERNAL "")
foreach(_off BUILD_SHARED_LIBS BUILD_CURL_EXE BUILD_TESTING BUILD_LIBCURL_DOCS BUILD_MISC_DOCS ENABLE_CURL_MANUAL BUILD_EXAMPLES
        CURL_USE_OPENSSL CURL_USE_LIBPSL CURL_USE_LIBSSH2 CURL_USE_PKGCONFIG CURL_ZLIB CURL_BROTLI CURL_ZSTD USE_NGHTTP2 USE_LIBIDN2)
    set(${_off} OFF CACHE STRING "" FORCE)
endforeach()
foreach(_on BUILD_STATIC_LIBS CURL_DISABLE_INSTALL HTTP_ONLY CURL_DISABLE_COOKIES)
    set(${_on} ON CACHE BOOL "" FORCE)
endforeach()
FetchContent_MakeAvailable(bof3_curl)

# Their licences, for tools/package.py.
configure_file(${bof3_curl_SOURCE_DIR}/COPYING ${CMAKE_BINARY_DIR}/licenses/curl-LICENSE.txt COPYONLY)
configure_file(${mbedtls_SOURCE_DIR}/LICENSE ${CMAKE_BINARY_DIR}/licenses/mbedtls-LICENSE.txt COPYONLY)
